from __future__ import annotations

from datetime import datetime, timezone
import asyncio
import json
import queue
import threading
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

import config as app_config
from common.runtime_log import get_runtime_logger
from common.coordination import initial_runtime_state
from common.module_modes import (
    compare_module_modes,
    default_modes_for_module,
    ensure_module_modes,
    execute_module_mode,
    module_horizon,
    validate_algo_params,
)
from common.rtdb_adapter import (
    ForecastDataSourceReader,
    GridModelReader,
    inspect_rtdb_database,
    rtdb_read_rows,
    rtdb_upsert_rows,
)
from common.sample_data import default_case
from common.schemas import (
    BatchRunRequest,
    CaseData,
    ControlEvent,
    ModeCompareRequest,
    ModuleLogEntry,
    ModuleModeConfig,
    ModuleModeCreateRequest,
    ModuleModeUpdateRequest,
    ModuleName,
    PlanRequest,
    RollingSimRequest,
    RuntimeState,
    SolverSettings,
)
from common.solvers import SolverFactory, SolverUnavailable
from common.store import ScheduleStore
from daily_plan.planner import DailyPlanner
from hourly_plan.planner import HourlyPlanner
from weekly_plan.planner import WeeklyPlanner


router = APIRouter(prefix="/api")
store = ScheduleStore()
forecast_reader = ForecastDataSourceReader()
model_reader = GridModelReader()
_async_jobs_lock = threading.RLock()
_async_jobs: dict[str, dict[str, Any]] = {}


def reload_datasources() -> None:
    """根据 config.py 当前生效的 workspace/scene 重新绑定主库、预测库与模型库实例。"""
    global store, forecast_reader, model_reader
    store = ScheduleStore()
    forecast_reader = ForecastDataSourceReader()
    model_reader = GridModelReader()


app_config.register_config_listener(reload_datasources)


class ForecastSyncRequest(BaseModel):
    module: ModuleName | None = None
    mode_id: str | None = None
    apply_to_case: bool = True


class RtdbUpsertRequest(BaseModel):
    db: str = "schedule"
    rows: list[dict[str, Any]] = Field(default_factory=list)


def _sync_case_from_db_sources() -> tuple[CaseData | None, dict[str, Any]]:
    """仅从真实 devices.db 电网模型 + renewgen.db/load.db 预测库装配 CaseData，绝不捏造预测或设备数据。"""
    model_reader.ensure_schema()
    forecast_reader.ensure_schemas()
    w_ren, _ = forecast_reader.load_renewgen("weekly", 168, 60)
    w_load, _ = forecast_reader.load_load("weekly", 168, 60)
    existing_fc = None
    if w_load is not None or w_ren:
        existing_fc = {
            "demand_kw": w_load if w_load is not None else [0.0] * 168,
            "wind_kw": (w_ren or {}).get("wind_kw", [0.0] * 168),
            "pv_kw": (w_ren or {}).get("pv_kw", [0.0] * 168),
        }
    return model_reader.load_case_from_devices_db(existing_forecast=existing_fc)


def ensure_case() -> CaseData:
    """获取当前真实电网模型：优先读 schedule.db，其次同步真实 devices.db；均为空时明确报错而不造假。"""
    case = store.load_case()
    if case is None:
        synced, meta = _sync_case_from_db_sources()
        if synced is None:
            raise HTTPException(
                status_code=503,
                detail=f"数据库尚无电网模型数据（已自动建表）：请先向 {model_reader.model_db} 写入真实设备数据或通过 PUT /api/case 写入 schedule.db",
            )
        case = synced
        store.save_case(case)
        store.save_runtime_state(initial_runtime_state(case))
    return case


def ensure_runtime_state(case: CaseData) -> RuntimeState:
    rt = store.load_runtime_state()
    if rt is None:
        rt = initial_runtime_state(case)
        store.save_runtime_state(rt)
    return rt


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _event(action: str, plan_id: str | None = None, detail: str = "") -> None:
    store.add_event(ControlEvent(action=action, plan_id=plan_id, detail=detail, created_at=_now()))


def _build_solver_settings(request: PlanRequest | RollingSimRequest) -> SolverSettings:
    return SolverSettings(
        name=request.solver,
        time_limit_seconds=request.time_limit_seconds or 30.0,
        mip_gap=request.mip_gap if request.mip_gap is not None else 0.01,
    )


@router.get("/health")
def health() -> dict:
    case = store.load_case()
    return {
        "status": "ok",
        "station": case.station_name if case else "未初始化",
        "database": str(store.db_path),
        "case_loaded": case is not None,
    }


@router.get("/case")
def get_case() -> dict | None:
    """纯只读 schedule.db 中的站区模型配置，不静默伪造内存数据。"""
    case = store.load_case()
    return case.model_dump(mode="json") if case is not None else None


@router.put("/case")
def put_case(case: CaseData) -> dict:
    store.save_case(case)
    _event("case_updated", detail="秦岭站风-光-氢-储-柴-荷资产与预测已更新")
    return case.model_dump(mode="json")


@router.post("/case/reset")
def reset_case() -> dict:
    synced, meta = _sync_case_from_db_sources()
    if synced is None:
        raise HTTPException(
            status_code=503,
            detail=f"电网模型库 {model_reader.model_db} 暂无设备记录（表结构已就绪），拒绝使用内存虚假数据重置",
        )
    store.save_case(synced)
    rt = initial_runtime_state(synced)
    store.save_runtime_state(rt)
    src = f"devices.db ({meta['counts']['diesel_units']}柴/{meta['counts']['batteries']}储)"
    _event("case_reset", detail=f"已重新加载真实电网模型并落盘至 schedule.db | 来源={src}")
    return synced.model_dump(mode="json")


class CaseSyncToModulesRequest(BaseModel):
    scope: str = Field(default="all", pattern="^(all|assets|security)$")
    modules: list[str] = Field(default_factory=lambda: ["weekly", "daily", "intraday"])


@router.post("/case/sync-to-modules")
def sync_case_to_modules(req: CaseSyncToModulesRequest | None = None) -> dict:
    """将配置台保存的站区设备台账与安全基线同步至周前/日前/日内计算模式，实现全站与三层调度联动。"""
    payload = req or CaseSyncToModulesRequest()
    base_case = store.load_case()
    if base_case is None:
        raise HTTPException(status_code=404, detail="schedule.db 暂无站区基础模型，请先同步电网模型或保存配置")

    updated_counts: dict[str, int] = {}
    total_updated = 0
    ts = _now()

    for mod_str in payload.modules:
        mod = _parse_module(mod_str)
        modes = ensure_module_modes(store, mod)
        cnt = 0
        for m in modes:
            c_dump = m.case_data.model_dump(mode="json")
            base_dump = base_case.model_dump(mode="json")
            algo = dict(m.algo_params or {})

            if payload.scope in ("all", "assets"):
                for k in ("station_name", "fuel_price_per_liter", "generators", "renewables", "batteries", "hydrogen_systems", "flexible_loads"):
                    if k in base_dump:
                        c_dump[k] = base_dump[k]
            if payload.scope in ("all", "security"):
                if "grid" in base_dump:
                    c_dump["grid"] = base_dump["grid"]
                if "security" in base_dump:
                    c_dump["security"] = base_dump["security"]
                    sec = base_dump["security"]
                    if "renewable_curtailment_penalty" in sec:
                        algo["curtailment_penalty"] = sec["renewable_curtailment_penalty"]
                    if mod.value == "daily":
                        for fk in ("load_reserve_fraction", "wind_reserve_fraction", "pv_reserve_fraction", "min_grid_forming_ratio"):
                            if fk in sec:
                                algo[fk] = sec[fk]

            updated_mode = m.model_copy(
                update={
                    "case_data": CaseData.model_validate(c_dump),
                    "algo_params": algo,
                    "updated_at": ts,
                }
            )
            store.save_module_mode(updated_mode)
            cnt += 1
            total_updated += 1

        updated_counts[mod.value] = cnt
        if cnt:
            store.add_module_log(
                ModuleLogEntry(
                    module=mod,
                    mode_id="__sync__",
                    level="INFO",
                    event="case_synced",
                    message=f"已从工程配置台同步站区基线 ({payload.scope}) 至 {cnt} 套计算模式",
                    created_at=ts,
                )
            )

    _event("case_sync_modules", detail=f"已将工程配置台基线({payload.scope})同步至 {total_updated} 套三层计算模式: {updated_counts}")
    return {"status": "ok", "scope": payload.scope, "updated_modes": total_updated, "modules": updated_counts}


@router.get("/runtime-state")
def get_runtime_state() -> dict | None:
    """纯只读 schedule.db 中的实时设备运行状态快照，不静默伪造内存数据。"""
    rt = store.load_runtime_state()
    return rt.model_dump(mode="json") if rt is not None else None


@router.put("/runtime-state")
def put_runtime_state(state: RuntimeState) -> dict:
    store.save_runtime_state(state)
    _event("runtime_state_updated", detail=f"实时运行状态已更新 (step={state.step_index})")
    return state.model_dump(mode="json")


@router.post("/runtime-state/reset")
def reset_runtime_state() -> dict:
    case = ensure_case()
    rt = initial_runtime_state(case)
    store.save_runtime_state(rt)
    _event("runtime_state_reset", detail="已重置设备实时运行状态")
    return rt.model_dump(mode="json")


@router.get("/solver")
def solver_catalog() -> dict:
    return {name: info.__dict__ for name, info in SolverFactory.catalog().items()}


def _normalize_kind(kind: str) -> str:
    if kind == "intraday":
        return "hourly"
    return kind


def _run_plan(kind: str, request: PlanRequest):
    normalized = _normalize_kind(kind)
    if normalized not in {"weekly", "daily", "hourly"}:
        raise HTTPException(status_code=404, detail=f"未知调度层级: {kind}")

    case = ensure_case()
    settings = _build_solver_settings(request)
    ctrl = store.control_state()

    def _make_progress_cb(mod_type: str):
        rlog = get_runtime_logger()
        def _cb(level: str, event: str, message: str) -> None:
            lv = str(level or "INFO").upper()
            if lv in {"WARN", "WARNING", "ERROR"} and rlog is not None:
                rlog.log(lv, mod_type, event, message)
        return _cb

    try:
        if normalized == "weekly":
            planner = WeeklyPlanner(case, solver_name=request.solver, solver_settings=settings)
            rt = request.runtime_state or (ensure_runtime_state(case) if request.use_runtime_state else None)
            result = planner.run(runtime_state=rt, forecast_override=request.forecast_override, progress_callback=_make_progress_cb("weekly"))
            ctrl.active_weekly_plan_id = result.plan_id
        elif normalized == "daily":
            parent_id = request.parent_plan_id or ctrl.active_weekly_plan_id
            parent_plan = store.get_plan(parent_id) if parent_id else None
            planner = DailyPlanner(case, solver_name=request.solver, solver_settings=settings)
            rt = request.runtime_state or (ensure_runtime_state(case) if request.use_runtime_state else None)
            result = planner.run_with_weekly(
                weekly_plan=parent_plan,
                day_index=request.day_index,
                runtime_state=rt,
                forecast_override=request.forecast_override,
                progress_callback=_make_progress_cb("daily"),
            )
            ctrl.active_daily_plan_id = result.plan_id
        else:
            parent_id = request.parent_plan_id or ctrl.active_daily_plan_id
            parent_plan = store.get_plan(parent_id) if parent_id else None
            planner = HourlyPlanner(case, solver_name=request.solver, solver_settings=settings)
            rt = request.runtime_state or (ensure_runtime_state(case) if request.use_runtime_state else None)
            start_step = request.start_step if request.start_step > 0 else (rt.step_index if rt else 0)
            result = planner.run_step(
                daily_plan=parent_plan,
                start_step=start_step,
                runtime_state=rt,
                forecast_override=request.forecast_override,
                progress_callback=_make_progress_cb("intraday"),
            )
            if result.terminal_state is not None and request.use_runtime_state:
                store.save_runtime_state(result.terminal_state)
    except SolverUnavailable as exc:
        rlog = get_runtime_logger()
        if rlog is not None:
            rlog.log("ERROR", normalized, "solver_unavailable", f"{normalized} 求解器不可用", exc=exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        rlog = get_runtime_logger()
        if rlog is not None:
            rlog.log("ERROR", normalized, "solve_failed", f"{normalized} MILP 求解失败", exc=exc)
        raise HTTPException(status_code=422, detail=f"MILP 求解失败: {exc}") from exc

    if result.status != "solved":
        rlog = get_runtime_logger()
        if rlog is not None:
            rlog.log("WARNING", normalized, "plan_not_solved", f"{normalized} 调度求解未得到可行解 status={result.status} plan_id={result.plan_id}")

    store.save_plan(result)
    store.update_control(ctrl)
    _event(
        f"{normalized}_solved",
        plan_id=result.plan_id,
        detail=f"{result.status} | 柴油 {result.fuel_summary.total_liters:.2f} L | 绿电渗透 {result.energy_metrics.renewable_penetration_pct:.1f}%",
    )
    return result.model_dump(mode="json")


@router.post("/{kind}-plan/solve")
def solve_plan(kind: str, request: PlanRequest):
    return _run_plan(kind, request)


@router.post("/intraday-plan/simulate")
def simulate_intraday_rolling(request: RollingSimRequest):
    case = ensure_case()
    settings = _build_solver_settings(request)
    ctrl = store.control_state()
    parent_id = request.parent_plan_id or ctrl.active_daily_plan_id
    parent_plan = store.get_plan(parent_id) if parent_id else None
    init_state = ensure_runtime_state(case)

    try:
        planner = HourlyPlanner(case, solver_name=request.solver, solver_settings=settings)
        sim = planner.run_rolling_simulation(
            rolling_steps=request.rolling_steps,
            daily_plan=parent_plan,
            start_step=request.start_step,
            initial_state=init_state,
            wind_perturbation_pct=request.wind_perturbation_pct,
            pv_perturbation_pct=request.pv_perturbation_pct,
            demand_perturbation_pct=request.demand_perturbation_pct,
        )
    except SolverUnavailable as exc:
        rlog = get_runtime_logger()
        if rlog is not None:
            rlog.log("ERROR", "intraday", "rolling_solver_unavailable", "日内滚动仿真求解器不可用", exc=exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        rlog = get_runtime_logger()
        if rlog is not None:
            rlog.log("ERROR", "intraday", "rolling_sim_failed", "日内滚动闭环仿真失败", exc=exc)
        raise HTTPException(status_code=422, detail=f"日内滚动闭环仿真失败: {exc}") from exc

    store.save_runtime_state(sim.final_state)
    _event(
        "intraday_rolling_simulated",
        plan_id=sim.simulation_id,
        detail=f"滚动 {sim.rolling_steps} 步 | 柴油 {sim.fuel_summary.total_liters:.2f} L | 绿电消纳 {sim.energy_metrics.renewable_utilization_pct:.1f}%",
    )
    return sim.model_dump(mode="json")


@router.post("/cascade/solve")
def solve_cascade(request: PlanRequest):
    """三层协同联动求解：周前(168×1h) -> 日前(96×15min) -> 日内滚动(16×15min)。"""
    case = ensure_case()
    settings = _build_solver_settings(request)
    try:
        w_plan = WeeklyPlanner(case, solver_name=request.solver, solver_settings=settings).run()
        store.save_plan(w_plan)

        d_plan = DailyPlanner(case, solver_name=request.solver, solver_settings=settings).run_with_weekly(
            weekly_plan=w_plan,
            day_index=request.day_index,
        )
        store.save_plan(d_plan)

        h_plan = HourlyPlanner(case, solver_name=request.solver, solver_settings=settings).run_step(
            daily_plan=d_plan,
            start_step=request.start_step,
        )
        store.save_plan(h_plan)
    except SolverUnavailable as exc:
        rlog = get_runtime_logger()
        if rlog is not None:
            rlog.log("ERROR", "cascade", "cascade_solver_unavailable", "三层联动求解器不可用", exc=exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        rlog = get_runtime_logger()
        if rlog is not None:
            rlog.log("ERROR", "cascade", "cascade_solve_failed", "三层联动 MILP 求解失败", exc=exc)
        raise HTTPException(status_code=422, detail=f"三层联动 MILP 求解失败: {exc}") from exc

    ctrl = store.control_state()
    ctrl.active_weekly_plan_id = w_plan.plan_id
    ctrl.active_daily_plan_id = d_plan.plan_id
    ctrl.last_published_plan_id = d_plan.plan_id
    ctrl.last_executed_plan_id = h_plan.plan_id
    store.update_control(ctrl)
    if h_plan.terminal_state is not None:
        store.save_runtime_state(h_plan.terminal_state)

    _event(
        "cascade_solved",
        plan_id=h_plan.plan_id,
        detail=f"周前({w_plan.plan_id}) → 日前({d_plan.plan_id}) → 日内({h_plan.plan_id}) 三层协同完成",
    )
    return {
        "weekly": w_plan.model_dump(mode="json"),
        "daily": d_plan.model_dump(mode="json"),
        "hourly": h_plan.model_dump(mode="json"),
    }


@router.get("/plans/{kind}")
def list_plans(kind: str, limit: int = 20):
    normalized = _normalize_kind(kind)
    if normalized not in {"weekly", "daily", "hourly"}:
        raise HTTPException(status_code=404, detail="未知调度层级")
    return {"plans": [plan.model_dump(mode="json") for plan in store.list_plans(normalized, limit=max(1, min(limit, 100)))]}


@router.get("/plans/id/{plan_id}")
def get_plan(plan_id: str):
    plan = store.get_plan(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="未找到指定计划")
    return plan.model_dump(mode="json")


@router.get("/control")
def get_control() -> dict:
    return store.control_state().model_dump(mode="json")


@router.post("/control/{action}")
def control(action: str, plan_id: str | None = None):
    if action not in {"validate", "publish", "pause", "resume", "execute", "rollback"}:
        raise HTTPException(status_code=404, detail="未知控制动作")
    state = store.control_state()
    target_plan = None
    if action in {"validate", "publish", "execute", "rollback"} and plan_id:
        target_plan = store.get_plan(plan_id)
        if target_plan is None:
            raise HTTPException(status_code=404, detail="未找到指定计划")

    if action == "pause":
        state.auto_hourly_enabled = False
    elif action == "resume":
        state.auto_hourly_enabled = True
    elif action == "publish":
        if not plan_id:
            raise HTTPException(status_code=409, detail="发布计划必须指定 plan_id")
        state.last_published_plan_id = plan_id
        if target_plan and target_plan.kind.value == "weekly":
            state.active_weekly_plan_id = plan_id
        elif target_plan and target_plan.kind.value == "daily":
            state.active_daily_plan_id = plan_id
    elif action == "execute":
        if not plan_id:
            raise HTTPException(status_code=409, detail="执行计划必须指定 plan_id")
        state.last_executed_plan_id = plan_id
        if target_plan and target_plan.terminal_state is not None:
            store.save_runtime_state(target_plan.terminal_state)
    elif action == "rollback":
        state.last_published_plan_id = None

    store.update_control(state)
    _event(action, plan_id, "控制指令执行完成")
    return state.model_dump(mode="json")


@router.get("/audit")
def audit(limit: int = 100):
    return {"events": [event.model_dump(mode="json") for event in store.list_events(max(1, min(limit, 500)))]}


@router.get("/dashboard/snapshot")
def dashboard_snapshot() -> dict:
    """大屏主页面聚合快照接口：100% 纯只读 schedule.db 与三大预测库，绝不返回内存伪造数据。"""
    case = store.load_case()
    rt = store.load_runtime_state()
    ctrl = store.control_state()
    latest_weekly = store.list_plans("weekly", limit=1)
    latest_daily = store.list_plans("daily", limit=1)
    latest_hourly = store.list_plans("hourly", limit=1)

    def _pick_tier_plan(plan_list, mod_name: str, kind_val: str):
        p_plan = next((p for p in plan_list if p.status == "solved" and p.dispatch), plan_list[0] if plan_list else None)
        summaries = store.list_module_run_summaries(mod_name, mode_id=None, limit=12)
        picked_sm = next((s for s in summaries if s.get("status") == "solved"), summaries[0] if summaries else None)
        m_run = store.get_module_run(picked_sm["run_id"]) if picked_sm else None
        if m_run is not None and (
            p_plan is None
            or (m_run.status == "solved" and p_plan.status != "solved")
            or (m_run.status == p_plan.status and m_run.created_at >= p_plan.created_at)
        ):
            from common.schemas import HorizonName, PlanResult, SolveReport

            return PlanResult(
                plan_id=m_run.run_id,
                kind=HorizonName(kind_val),
                horizon_steps=m_run.horizon_steps,
                interval_minutes=m_run.interval_minutes,
                status=m_run.status,
                parent_plan_id=m_run.parent_run_id,
                dispatch=m_run.dispatch,
                # 周前/日前在大屏快照中不再重复传输与 dispatch 相同的 executed_dispatch
                executed_dispatch=m_run.executed_dispatch if kind_val == "hourly" else [],
                fuel_summary=m_run.fuel_summary,
                energy_metrics=m_run.energy_metrics,
                security_report=m_run.security_report,
                terminal_state=m_run.terminal_state,
                solver_report=SolveReport(
                    solver=m_run.solver,
                    status="ok" if m_run.status == "solved" else m_run.status,
                    termination="optimal" if m_run.status == "solved" else m_run.status,
                    objective=m_run.objective,
                    mip_gap=m_run.mip_gap,
                    elapsed_seconds=m_run.elapsed_seconds,
                ),
                created_at=m_run.created_at,
            )
        return p_plan

    w_plan = _pick_tier_plan(latest_weekly, "weekly", "weekly")
    d_plan = _pick_tier_plan(latest_daily, "daily", "daily")
    h_plan = _pick_tier_plan(latest_hourly, "intraday", "hourly")

    def _plan_weather(mod_key: str, plan_obj, default_steps: int, default_iv: int) -> dict | None:
        steps = len(plan_obj.dispatch) if (plan_obj is not None and plan_obj.dispatch) else default_steps
        iv = plan_obj.interval_minutes if (plan_obj is not None and plan_obj.dispatch) else default_iv
        weather_data, _ = forecast_reader.load_weather(
            module=mod_key,
            steps=steps,
            interval_minutes=iv,
        )
        return weather_data

    # 若 schedule.db 尚无模型但 devices.db 已就绪，自动从真实电网模型库落盘至 schedule.db
    if case is None:
        synced, _ = _sync_case_from_db_sources()
        if synced is not None:
            store.save_case(synced)
            rt_init = initial_runtime_state(synced)
            store.save_runtime_state(rt_init)
            case = synced
            rt = rt_init

    ds_full = forecast_reader.status_summary(store.db_path, model_reader.model_db, include_row_counts=False)
    ds_compact = {
        k: {
            "path": v["path"],
            "exists": v["exists"],
            "storage_format": v["storage_format"],
            "table_count": len(v["tables"]),
        }
        for k, v in ds_full.items()
    }

    def _tier_eval_brief(mod_name: str) -> dict:
        """汇总单层多模式最新有效求解的轻量评价摘要（零 dispatch / case_data 反序列化）。"""
        modes = store.list_module_mode_briefs(mod_name)
        valid_items: list[dict] = []
        mode_briefs: list[dict] = []
        for m in modes:
            sm = store.latest_module_run_summary(mod_name, m["mode_id"])
            is_valid = bool(sm and sm.get("status") == "solved")
            item = {
                "mode_id": m["mode_id"],
                "name": m["name"],
                "status": sm.get("status") if sm else None,
                "valid": is_valid,
                "diesel_liters": round(float(sm.get("diesel_liters", 0.0)), 2) if is_valid else None,
                "renewable_penetration_pct": round(float(sm.get("renewable_penetration_pct", 0.0)), 1) if is_valid else None,
                "renewable_utilization_pct": round(float(sm.get("renewable_utilization_pct", 0.0)), 1) if is_valid else None,
                "operating_cost_cny": round(float(sm.get("operating_cost_cny", 0.0)), 1) if is_valid else None,
                "security_passed": bool(sm.get("security_passed")) if is_valid else None,
                "coordination_linked": bool(sm.get("coordination_linked")) if is_valid else False,
            }
            mode_briefs.append(item)
            if is_valid:
                valid_items.append(item)

        if not valid_items:
            return {
                "module": mod_name,
                "total_count": len(modes),
                "valid_count": 0,
                "baseline_mode_id": None,
                "baseline_mode_name": None,
                "baseline_diesel_liters": None,
                "best_diesel_mode_id": None,
                "best_diesel_mode_name": None,
                "best_diesel_liters": None,
                "max_diesel_saving_liters": None,
                "max_diesel_saving_pct": None,
                "best_renewable_util_pct": None,
                "lowest_cost_cny": None,
                "modes": mode_briefs,
            }

        baseline = next((x for x in valid_items if "baseline" in x["mode_id"].lower()), None)
        if baseline is None:
            baseline = max(valid_items, key=lambda x: x["diesel_liters"])
        best_diesel = min(valid_items, key=lambda x: x["diesel_liters"])
        best_util = max(valid_items, key=lambda x: x["renewable_utilization_pct"])
        lowest_cost = min(valid_items, key=lambda x: x["operating_cost_cny"])
        base_l = float(baseline["diesel_liters"])
        best_l = float(best_diesel["diesel_liters"])
        save_l = round(base_l - best_l, 2)
        save_pct = round(100.0 * save_l / base_l, 1) if base_l > 1e-6 else 0.0
        return {
            "module": mod_name,
            "total_count": len(modes),
            "valid_count": len(valid_items),
            "baseline_mode_id": baseline["mode_id"],
            "baseline_mode_name": baseline["name"],
            "baseline_diesel_liters": base_l,
            "best_diesel_mode_id": best_diesel["mode_id"],
            "best_diesel_mode_name": best_diesel["name"],
            "best_diesel_liters": best_l,
            "max_diesel_saving_liters": save_l,
            "max_diesel_saving_pct": save_pct,
            "best_renewable_util_pct": best_util["renewable_utilization_pct"],
            "lowest_cost_cny": lowest_cost["operating_cost_cny"],
            "modes": mode_briefs,
        }

    return {
        "station": case.station_name if case is not None else None,
        "case": case.model_dump(mode="json") if case is not None else None,
        "runtime_state": rt.model_dump(mode="json") if rt is not None else None,
        "control": ctrl.model_dump(mode="json"),
        "module_controls": {
            m: store.get_module_control(m).model_dump(mode="json")
            for m in ("weekly", "daily", "intraday")
        },
        "solvers": {name: info.__dict__ for name, info in SolverFactory.catalog().items()},
        "plans": {
            "weekly": w_plan.model_dump(mode="json") if w_plan else None,
            "daily": d_plan.model_dump(mode="json") if d_plan else None,
            "hourly": h_plan.model_dump(mode="json") if h_plan else None,
        },
        "evaluations": {
            "weekly": _tier_eval_brief("weekly"),
            "daily": _tier_eval_brief("daily"),
            "intraday": _tier_eval_brief("intraday"),
        },
        "weather": {
            "weekly": _plan_weather("weekly", w_plan, 168, 60),
            "daily": _plan_weather("daily", d_plan, 96, 15),
            "hourly": _plan_weather("intraday", h_plan, 16, 15),
        },
        "datasources": ds_compact,
        "generated_at": _now(),
    }


# ==================== 三模块多计算模式隔离 API ====================

def _parse_module(module: str) -> ModuleName:
    try:
        return ModuleName(module)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=f"未知调度模块: {module}") from exc


@router.get("/modules/{module}/modes")
def list_module_modes(module: str) -> dict:
    mod = _parse_module(module)
    if store.load_case() is None:
        synced, _ = _sync_case_from_db_sources()
        if synced is not None:
            store.save_case(synced)
            if store.load_runtime_state() is None:
                store.save_runtime_state(initial_runtime_state(synced))
    modes = ensure_module_modes(store, mod)
    items = []
    for m in modes:
        latest = store.latest_module_run_summary(mod.value, m.mode_id)
        d = m.model_dump(mode="json")
        d["latest_run_summary"] = (
            {
                "run_id": latest["run_id"],
                "parent_run_id": latest.get("parent_run_id"),
                "status": latest["status"],
                "total_load_kwh": latest.get("total_load_kwh", 0.0),
                "renewable_used_kwh": latest.get("renewable_used_kwh", 0.0),
                "diesel_generation_kwh": latest.get("diesel_generation_kwh", 0.0),
                "curtailment_kwh": latest.get("curtailment_kwh", 0.0),
                "operating_cost_cny": latest.get("operating_cost_cny", 0.0),
                "diesel_liters": latest.get("diesel_liters", 0.0),
                "renewable_penetration_pct": latest.get("renewable_penetration_pct", 0.0),
                "renewable_utilization_pct": latest.get("renewable_utilization_pct", 0.0),
                "security_passed": bool(latest.get("security_passed", False)),
                "coordination_linked": bool(latest.get("coordination_linked", False)),
                "elapsed_seconds": latest.get("elapsed_seconds", 0.0),
                "created_at": latest.get("created_at"),
            }
            if latest
            else None
        )
        items.append(d)
    return {"module": mod.value, "horizon": module_horizon(mod).model_dump(mode="json"), "modes": items}


@router.get("/modules/{module}/modes/{mode_id}")
def get_module_mode(module: str, mode_id: str, include_latest_run: bool = True) -> dict:
    mod = _parse_module(module)
    ensure_module_modes(store, mod)
    mode = store.get_module_mode(mod.value, mode_id)
    if mode is None:
        raise HTTPException(status_code=404, detail=f"未找到计算模式: {mode_id}")
    if not include_latest_run:
        return {
            "mode": mode.model_dump(mode="json"),
            "latest_run": None,
            "latest_run_summary": store.latest_module_run_summary(mod.value, mode_id),
        }
    latest = store.latest_module_run(mod.value, mode_id)
    return {
        "mode": mode.model_dump(mode="json"),
        "latest_run": latest.model_dump(mode="json") if latest else None,
    }


@router.post("/modules/{module}/modes")
def create_module_mode(module: str, req: ModuleModeCreateRequest) -> dict:
    mod = _parse_module(module)
    modes = ensure_module_modes(store, mod)
    clean_id = req.mode_id.strip().replace(" ", "_")
    if store.get_module_mode(mod.value, clean_id) is not None:
        raise HTTPException(status_code=409, detail=f"计算模式 '{clean_id}' 已存在")

    source = store.get_module_mode(mod.value, req.clone_from_mode_id) if req.clone_from_mode_id else (modes[0] if modes else None)
    if source is None:
        stored_case = store.load_case()
        if stored_case is None:
            raise HTTPException(status_code=503, detail=f"数据库尚无真实电网模型，无法创建计算模式 '{clean_id}'")
        source = default_modes_for_module(mod, base_case=stored_case)[0]

    new_mode = source.model_copy(
        deep=True,
        update={
            "mode_id": clean_id,
            "name": req.name.strip(),
            "description": req.description.strip(),
            "updated_at": _now(),
        },
    )
    store.save_module_mode(new_mode)
    store.add_module_log(
        ModuleLogEntry(
            module=mod,
            mode_id=clean_id,
            level="INFO",
            event="mode_created",
            message=f"新建独立计算模式 [{new_mode.name}] ({clean_id})，克隆自 {source.mode_id}",
            created_at=_now(),
        )
    )
    return new_mode.model_dump(mode="json")


@router.put("/modules/{module}/modes/{mode_id}")
def update_module_mode(module: str, mode_id: str, req: ModuleModeUpdateRequest) -> dict:
    mod = _parse_module(module)
    ensure_module_modes(store, mod)
    existing = store.get_module_mode(mod.value, mode_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"未找到计算模式: {mode_id}")

    horizon = module_horizon(mod)
    updates: dict = {"updated_at": _now()}
    if req.name is not None:
        updates["name"] = req.name.strip() or existing.name
    if req.description is not None:
        updates["description"] = req.description
    if req.case_data is not None:
        updates["case_data"] = req.case_data
    if req.input_forecast is not None:
        for key in ("demand_kw", "wind_kw", "pv_kw"):
            vals = req.input_forecast.get(key)
            if vals is None or len(vals) != horizon.steps:
                raise HTTPException(status_code=422, detail=f"输入序列 {key} 长度必须为 {horizon.steps}")
            if any(float(v) < 0 for v in vals):
                raise HTTPException(status_code=422, detail=f"输入序列 {key} 不能包含负数")
        updates["input_forecast"] = {
            k: [round(float(v), 3) for v in req.input_forecast[k]] for k in ("demand_kw", "wind_kw", "pv_kw")
        }
    if req.runtime_state is not None:
        updates["runtime_state"] = req.runtime_state
    if req.algo_params is not None:
        try:
            updates["algo_params"] = validate_algo_params(mod, {**existing.algo_params, **req.algo_params})
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"算法参数校验失败: {exc}") from exc

    updated = existing.model_copy(update=updates)
    store.save_module_mode(updated)
    store.add_module_log(
        ModuleLogEntry(
            module=mod,
            mode_id=mode_id,
            level="INFO",
            event="mode_updated",
            message=f"模式 [{updated.name}] 独享模型/输入曲线/算法参数已保存",
            created_at=_now(),
        )
    )
    return updated.model_dump(mode="json")


@router.delete("/modules/{module}/modes/{mode_id}")
def delete_module_mode(module: str, mode_id: str) -> dict:
    mod = _parse_module(module)
    modes = ensure_module_modes(store, mod)
    if len(modes) <= 1:
        raise HTTPException(status_code=409, detail="每个模块至少保留 1 个计算模式")
    deleted = store.delete_module_mode(mod.value, mode_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"未找到计算模式: {mode_id}")
    store.add_module_log(
        ModuleLogEntry(
            module=mod,
            mode_id=mode_id,
            level="WARN",
            event="mode_deleted",
            message=f"已删除计算模式 {mode_id}",
            created_at=_now(),
        )
    )
    return {"deleted": True, "module": mod.value, "mode_id": mode_id}


@router.post("/modules/{module}/modes/{mode_id}/reset")
def reset_module_mode(module: str, mode_id: str) -> dict:
    mod = _parse_module(module)
    stored_case = store.load_case()
    if stored_case is None:
        synced, _ = _sync_case_from_db_sources()
        if synced is None:
            raise HTTPException(status_code=503, detail=f"数据库尚无真实电网模型，无法重置模式 {mode_id}")
        store.save_case(synced)
        stored_case = synced
    defaults = {m.mode_id: m for m in default_modes_for_module(mod, base_case=stored_case)}
    base = defaults.get(mode_id) or next(iter(defaults.values())).model_copy(update={"mode_id": mode_id})
    store.save_module_mode(base)
    store.add_module_log(
        ModuleLogEntry(
            module=mod,
            mode_id=mode_id,
            level="WARN",
            event="mode_reset",
            message=f"已基于数据库真实模型恢复计算模式 [{base.name}]",
            created_at=_now(),
        )
    )
    return base.model_dump(mode="json")


@router.post("/modules/{module}/modes/{mode_id}/run")
def run_module_mode(module: str, mode_id: str) -> dict:
    mod = _parse_module(module)
    try:
        record = execute_module_mode(store, mod, mode_id)
    except SolverUnavailable as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"模式求解失败: {exc}") from exc
    return record.model_dump(mode="json")


@router.post("/modules/{module}/batch-run")
def batch_run_module_modes(module: str, req: BatchRunRequest) -> dict:
    mod = _parse_module(module)
    modes = ensure_module_modes(store, mod)
    target_ids = req.mode_ids if req.mode_ids else [m.mode_id for m in modes]
    results = []
    for mid in target_ids:
        try:
            rec = execute_module_mode(store, mod, mid)
            results.append(rec.model_dump(mode="json"))
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"批量运行模式 {mid} 失败: {exc}") from exc
    comparison = compare_module_modes(store, mod, mode_ids=target_ids)
    return {"module": mod.value, "runs": results, "comparison": comparison}


@router.post("/modules/{module}/compare")
def compare_modes(module: str, req: ModeCompareRequest) -> dict:
    mod = _parse_module(module)
    return compare_module_modes(store, mod, mode_ids=req.mode_ids or None, baseline_mode_id=req.baseline_mode_id)


@router.post("/modules/{module}/modes/{mode_id}/runtime-state/reset")
def reset_module_mode_runtime_state(module: str, mode_id: str) -> dict:
    """仅重置指定调度模块指定计算模式的实时初态，绝不影响其他模块与其他模式。"""
    mod = _parse_module(module)
    ensure_module_modes(store, mod)
    existing = store.get_module_mode(mod.value, mode_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"未找到计算模式: {mode_id}")
    rt = initial_runtime_state(existing.case_data)
    updated = existing.model_copy(update={"runtime_state": rt, "updated_at": _now()})
    store.save_module_mode(updated)
    store.add_module_log(
        ModuleLogEntry(
            module=mod,
            mode_id=mode_id,
            level="WARN",
            event="runtime_state_reset",
            message=f"已重置 {mod.value}/{existing.name} 独立设备实时初态",
            created_at=_now(),
        )
    )
    return rt.model_dump(mode="json")


@router.get("/modules/{module}/control")
def get_module_control_state(module: str) -> dict:
    """获取指定调度模块（周前/日前/日内）独立的运行控制与发布状态。"""
    mod = _parse_module(module)
    return store.get_module_control(mod.value).model_dump(mode="json")


@router.post("/modules/{module}/control/{action}")
def module_control_action(module: str, action: str, mode_id: str | None = None) -> dict:
    """对指定调度模块执行独立控制操作（pause/resume/publish/rollback），审计写入本模块日志。"""
    mod = _parse_module(module)
    state = store.get_module_control(mod.value)
    if action == "pause":
        state.auto_enabled = False
        detail = f"已暂停 {mod.value} 模块自动调度"
        lvl = "WARN"
    elif action == "resume":
        state.auto_enabled = True
        detail = f"已恢复 {mod.value} 模块自动调度"
        lvl = "INFO"
    elif action == "publish":
        latest = store.latest_module_run(mod.value, mode_id or state.active_mode_id) or store.latest_module_run(mod.value, None)
        if latest is None:
            raise HTTPException(status_code=404, detail=f"{mod.value} 模块尚无可发布的运行结果")
        state.published_run_id = latest.run_id
        state.active_mode_id = latest.mode_id
        detail = f"已发布 {mod.value} 模块计划 {latest.run_id} (模式 {latest.mode_name})"
        lvl = "INFO"
    elif action == "rollback":
        prev = state.published_run_id
        state.published_run_id = None
        detail = f"已回退撤销 {mod.value} 模块发布版本 {prev or '—'}"
        lvl = "WARN"
    else:
        raise HTTPException(status_code=404, detail=f"未知控制动作: {action}")

    saved = store.update_module_control(state)
    store.add_module_log(
        ModuleLogEntry(
            module=mod,
            mode_id=saved.active_mode_id,
            run_id=saved.published_run_id,
            level=lvl,  # type: ignore[arg-type]
            event=f"control_{action}",
            message=detail,
            created_at=_now(),
        )
    )
    return saved.model_dump(mode="json")


def _prune_async_jobs() -> None:
    """保留最近 200 条异步计算任务状态，防止内存长期增长。"""
    if len(_async_jobs) <= 200:
        return
    finished = [jid for jid, info in _async_jobs.items() if info.get("status") != "running"]
    for jid in finished[: max(0, len(_async_jobs) - 160)]:
        _async_jobs.pop(jid, None)


@router.get("/modules/{module}/runs")
def get_module_runs(
    module: str,
    mode_id: str | None = None,
    limit: int = 30,
    include_dispatch: bool = False,
) -> dict:
    mod = _parse_module(module)
    capped = max(1, min(limit, 100))
    if include_dispatch:
        runs = store.list_module_runs(mod.value, mode_id=mode_id, limit=capped)
        return {"module": mod.value, "runs": [r.model_dump(mode="json") for r in runs]}
    summaries = store.list_module_run_summaries(mod.value, mode_id=mode_id, limit=capped)
    return {"module": mod.value, "runs": summaries}


@router.post("/modules/{module}/modes/{mode_id}/run-async")
def run_module_mode_async(module: str, mode_id: str) -> dict:
    """后台异步启动指定模式 MILP 求解（同模式并发防重入），配合 SSE 日志流实时追踪计算过程。"""
    mod = _parse_module(module)
    ensure_module_modes(store, mod)
    if store.get_module_mode(mod.value, mode_id) is None:
        raise HTTPException(status_code=404, detail=f"未找到计算模式: {mode_id}")

    with _async_jobs_lock:
        for existing in _async_jobs.values():
            if (
                existing.get("module") == mod.value
                and existing.get("mode_id") == mode_id
                and existing.get("status") == "running"
            ):
                return {**existing, "deduplicated": True}
        _prune_async_jobs()
        job_id = f"job-{mod.value}-{uuid.uuid4().hex[:8]}"
        _async_jobs[job_id] = {
            "job_id": job_id,
            "module": mod.value,
            "mode_id": mode_id,
            "status": "running",
            "run_id": None,
            "error": None,
            "started_at": _now(),
            "finished_at": None,
        }

    active_store = store

    def _worker() -> None:
        try:
            rec = execute_module_mode(active_store, mod, mode_id)
            with _async_jobs_lock:
                _async_jobs[job_id].update(
                    {
                        "status": "completed",
                        "run_id": rec.run_id,
                        "solve_status": rec.status,
                        "finished_at": _now(),
                    }
                )
        except Exception as exc:
            rlog = get_runtime_logger()
            if rlog is not None:
                rlog.log("ERROR", str(mod), "async_job_failed", f"异步求解任务失败 job_id={job_id} mode={mode_id}", exc=exc)
            with _async_jobs_lock:
                _async_jobs[job_id].update(
                    {
                        "status": "failed",
                        "error": str(exc),
                        "finished_at": _now(),
                    }
                )

    threading.Thread(target=_worker, name=job_id, daemon=True).start()
    return dict(_async_jobs[job_id])


@router.post("/modules/{module}/batch-run-async")
def batch_run_module_modes_async(module: str, req: BatchRunRequest) -> dict:
    """后台异步串行批量求解多套计算模式，避免长时间同步 HTTP 阻塞并通过 SSE 推送进度。"""
    mod = _parse_module(module)
    modes = ensure_module_modes(store, mod)
    target_ids = req.mode_ids if req.mode_ids else [m.mode_id for m in modes]

    with _async_jobs_lock:
        for existing in _async_jobs.values():
            if (
                existing.get("module") == mod.value
                and existing.get("mode_id") == "__batch__"
                and existing.get("status") == "running"
            ):
                return {**existing, "deduplicated": True}
        _prune_async_jobs()
        job_id = f"batch-{mod.value}-{uuid.uuid4().hex[:8]}"
        _async_jobs[job_id] = {
            "job_id": job_id,
            "module": mod.value,
            "mode_id": "__batch__",
            "mode_ids": target_ids,
            "total": len(target_ids),
            "completed": 0,
            "status": "running",
            "run_ids": [],
            "error": None,
            "started_at": _now(),
            "finished_at": None,
        }

    active_store = store

    def _batch_worker() -> None:
        run_ids: list[str] = []
        try:
            for idx, mid in enumerate(target_ids, 1):
                active_store.add_module_log(
                    ModuleLogEntry(
                        module=mod,
                        mode_id=mid,
                        level="INFO",
                        event="batch_progress",
                        message=f"[批量 {idx}/{len(target_ids)}] 正在求解模式 {mid}…",
                        created_at=_now(),
                    )
                )
                rec = execute_module_mode(active_store, mod, mid)
                run_ids.append(rec.run_id)
                with _async_jobs_lock:
                    _async_jobs[job_id]["completed"] = idx
                    _async_jobs[job_id]["run_ids"] = list(run_ids)
            active_store.add_module_log(
                ModuleLogEntry(
                    module=mod,
                    mode_id="__batch__",
                    level="INFO",
                    event="batch_completed",
                    message=f"[批量完成] 已求解全部 {len(target_ids)} 套模式，可直接查看多模式评价与对比",
                    created_at=_now(),
                )
            )
            with _async_jobs_lock:
                _async_jobs[job_id].update({"status": "completed", "finished_at": _now()})
        except Exception as exc:
            active_store.add_module_log(
                ModuleLogEntry(
                    module=mod,
                    mode_id="__batch__",
                    level="ERROR",
                    event="run_failed",
                    message=f"批量求解中断: {exc}",
                    created_at=_now(),
                )
            )
            with _async_jobs_lock:
                _async_jobs[job_id].update({"status": "failed", "error": str(exc), "finished_at": _now()})

    threading.Thread(target=_batch_worker, name=job_id, daemon=True).start()
    return dict(_async_jobs[job_id])


@router.get("/modules/{module}/jobs/{job_id}")
def get_module_job_status(module: str, job_id: str) -> dict:
    _parse_module(module)
    with _async_jobs_lock:
        info = _async_jobs.get(job_id)
    if info is None:
        raise HTTPException(status_code=404, detail=f"未找到计算任务: {job_id}")
    return dict(info)


@router.get("/modules/{module}/logs")
def get_module_logs(
    module: str,
    mode_id: str | None = None,
    limit: int = 120,
    after_id: int | None = None,
) -> dict:
    mod = _parse_module(module)
    ensure_module_modes(store, mod)
    logs = store.list_module_logs(mod.value, mode_id=mode_id, limit=max(1, min(limit, 500)), after_id=after_id)
    return {"module": mod.value, "logs": [entry.model_dump(mode="json") for entry in logs]}


@router.get("/modules/{module}/logs/stream")
async def stream_module_logs(module: str, request: Request, mode_id: str | None = None, after_id: int = 0):
    """SSE 实时计算日志流：毫秒级推送 MILP 建模、跨层衔接、求解器迭代与落库全过程日志。"""
    mod = _parse_module(module)
    ensure_module_modes(store, mod)

    async def event_generator():
        sub_q = store.subscribe_module_logs(mod.value)
        last_id = int(after_id or 0)
        try:
            # 首次建立连接时若指定 after_id > 0，补发断点之后的增量日志
            if last_id > 0:
                backlog = store.list_module_logs(mod.value, mode_id=mode_id, limit=200, after_id=last_id)
                for entry in backlog:
                    last_id = max(last_id, entry.id)
                    yield f"id: {entry.id}\ndata: {json.dumps(entry.model_dump(mode='json'), ensure_ascii=False)}\n\n"
            yield f"event: connected\ndata: {json.dumps({'module': mod.value, 'mode_id': mode_id}, ensure_ascii=False)}\n\n"

            idle_ticks = 0
            while True:
                if await request.is_disconnected():
                    break
                try:
                    item = sub_q.get_nowait()
                    if mode_id and item.get("mode_id") != mode_id:
                        continue
                    item_id = int(item.get("id", 0))
                    if item_id <= last_id:
                        continue
                    last_id = item_id
                    idle_ticks = 0
                    yield f"id: {item_id}\ndata: {json.dumps(item, ensure_ascii=False)}\n\n"
                except queue.Empty:
                    idle_ticks += 1
                    if idle_ticks >= 60:
                        idle_ticks = 0
                        yield ": keepalive\n\n"
                    await asyncio.sleep(0.2)
        finally:
            store.unsubscribe_module_logs(sub_q)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "Content-Encoding": "identity",
            "X-Accel-Buffering": "no",
        },
    )


# ==================== 外部预测数据库同步与 RTDB 读写 API ====================

def _resolve_db_path(db_key: str):
    key = (db_key or "schedule").strip().lower()
    mapping = {
        "schedule": store.db_path,
        "model": model_reader.model_db,
        "renewgen": forecast_reader.renewgen_db,
        "load": forecast_reader.load_db,
        "weather": forecast_reader.weather_db,
    }
    if key not in mapping:
        raise HTTPException(status_code=404, detail=f"未知数据库标识: {db_key}")
    return key, mapping[key]


@router.get("/datasources/status")
def datasources_status() -> dict:
    """查看电网模型、新能源/负荷/气象预测库与 schedule.db 五大数据库实时状态及 RTDB 目录信息。"""
    summary = forecast_reader.status_summary(store.db_path, model_reader.model_db)
    summary["workspace"] = str(app_config.get_workspace())
    summary["runtime"] = app_config.get_runtime()
    summary["scene"] = app_config.get_scene()
    return summary


@router.post("/datasources/sync-model")
def sync_model_from_devices_db() -> dict:
    """从当前 workspace/scene 对应的 devices.db 读取真实电网台账并写入 schedule.db。"""
    case, meta = _sync_case_from_db_sources()
    if case is None:
        raise HTTPException(status_code=404, detail=f"未找到可用电网模型库: {model_reader.model_db}")
    store.save_case(case)
    rt = initial_runtime_state(case)
    store.save_runtime_state(rt)
    _event("model_synced", detail=f"已从 devices.db 同步真实电网模型至 schedule.db | {meta.get('counts')}")
    return {"synced": True, "meta": meta, "case": case.model_dump(mode="json")}


@router.post("/datasources/sync-forecast")
def sync_forecast_from_dbs(req: ForecastSyncRequest) -> dict:
    """从 renewgen.db / load.db / weather.db 拉取最新预测，更新全站算例或指定模块计算模式。"""
    mod = req.module or ModuleName.weekly
    horizon = module_horizon(mod)

    ren_data, ren_meta = forecast_reader.load_renewgen(mod.value, horizon.steps, horizon.interval_minutes)
    load_data, load_meta = forecast_reader.load_load(mod.value, horizon.steps, horizon.interval_minutes)
    weather_data, weather_meta = forecast_reader.load_weather(
        mod.value,
        horizon.steps,
        horizon.interval_minutes,
    )

    updated_targets: list[str] = []
    synced_forecast: dict[str, list[float]] = {}

    # 1. 更新指定模块模式（或该模块全部/首个模式）
    if req.module is not None:
        modes = ensure_module_modes(store, mod)
        target_mode = store.get_module_mode(mod.value, req.mode_id) if req.mode_id else modes[0]
        if target_mode is None:
            raise HTTPException(status_code=404, detail=f"未找到计算模式: {req.mode_id}")
        merged_fc = {
            "demand_kw": load_data if load_data is not None else list(target_mode.input_forecast["demand_kw"]),
            "wind_kw": ren_data["wind_kw"] if (ren_data and "wind_kw" in ren_data) else list(target_mode.input_forecast["wind_kw"]),
            "pv_kw": ren_data["pv_kw"] if (ren_data and "pv_kw" in ren_data) else list(target_mode.input_forecast["pv_kw"]),
        }
        updated_mode = target_mode.model_copy(update={"input_forecast": merged_fc, "updated_at": _now()})
        store.save_module_mode(updated_mode)
        store.add_module_log(
            ModuleLogEntry(
                module=mod,
                mode_id=updated_mode.mode_id,
                level="INFO",
                event="forecast_synced",
                message=(
                    f"已同步外部预测库 | renewgen={ren_meta.get('source')} | "
                    f"load={load_meta.get('source')} | weather={weather_meta.get('source')}"
                ),
                created_at=_now(),
            )
        )
        updated_targets.append(f"{mod.value}:{updated_mode.mode_id}")
        synced_forecast = merged_fc

    # 2. 更新全站主算例 168h 预测基准（当 apply_to_case=True 且存在外部周前预测数据时）
    if req.apply_to_case:
        case = ensure_case()
        w_ren, _ = forecast_reader.load_renewgen("weekly", 168, 60)
        w_load, _ = forecast_reader.load_load("weekly", 168, 60)
        if w_ren or w_load:
            fc_patch: dict[str, Any] = {}
            if w_load is not None:
                fc_patch["demand_kw"] = w_load
            if w_ren and "wind_kw" in w_ren:
                fc_patch["wind_kw"] = w_ren["wind_kw"]
            if w_ren and "pv_kw" in w_ren:
                fc_patch["pv_kw"] = w_ren["pv_kw"]
            if fc_patch:
                case = case.model_copy(update={"forecast": case.forecast.model_copy(update=fc_patch)})
                store.save_case(case)
                updated_targets.append("case:weekly_168h")
                if not synced_forecast:
                    synced_forecast = {
                        "demand_kw": list(case.forecast.demand_kw),
                        "wind_kw": list(case.forecast.wind_kw),
                        "pv_kw": list(case.forecast.pv_kw),
                    }

    return {
        "module": mod.value,
        "updated_targets": updated_targets,
        "sources": {
            "renewgen": ren_meta,
            "load": load_meta,
            "weather": weather_meta,
        },
        "input_forecast": synced_forecast,
        "weather_preview": {
            "steps": weather_data["steps"] if weather_data else 0,
            "source": weather_data.get("source", "rtdb_sqlite") if weather_data else weather_meta.get("source", "missing"),
            "windows_count": len(weather_data.get("windows", [])) if weather_data else 0,
        },
    }


@router.get("/rtdb/tables")
def list_rtdb_tables(db: str = "schedule") -> dict:
    """查看指定 RTDB 数据库（schedule/renewgen/load/weather）的全部逻辑表与字段目录。"""
    _, path = _resolve_db_path(db)
    return inspect_rtdb_database(path)


@router.get("/rtdb/table/{table}")
def read_rtdb_table(
    table: str,
    db: str = "schedule",
    order_by: str | None = None,
    descending: bool = False,
    limit: int = 200,
) -> dict:
    """只读查询指定 RTDB 逻辑表记录（自动兼容原生表与 rtdb_data_* 托管分表）。"""
    key, path = _resolve_db_path(db)
    try:
        rows = rtdb_read_rows(path, table, order_by=order_by, descending=descending, limit=limit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"db": key, "path": str(path), "table": table, "count": len(rows), "rows": rows}


@router.post("/rtdb/table/{table}/upsert")
def upsert_rtdb_table(table: str, req: RtdbUpsertRequest) -> dict:
    """向调度结果 RTDB（schedule.db）按主键原子写入/更新行数据；外部预测库强制只读保护。"""
    key, path = _resolve_db_path(req.db)
    if key != "schedule":
        raise HTTPException(status_code=403, detail=f"外部预测库 '{key}' 为只读数据源，仅允许写入 schedule RTDB")
    try:
        written = rtdb_upsert_rows(path, table, req.rows)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"db": key, "table": table, "written": written}


@router.get("/runtime-logs/files")
def list_runtime_log_files(date: str = "", name: str = "") -> dict:
    """按日期/名称列出按天存储的运行 .log 日志文件。"""
    return get_runtime_logger().list_files(date_str=date, name_filter=name)


@router.get("/runtime-logs/read")
def read_runtime_log_file(
    file: str = "",
    date: str = "",
    name: str = "",
    level: str = "",
    type: str = "",
    keyword: str = "",
    limit: int = 500,
    order: str = "desc",
) -> dict:
    """读取并按类型/级别/关键字过滤 .log 文件内容。"""
    try:
        return get_runtime_logger().read_logs(
            file_name=file,
            date_str=date,
            name_filter=name,
            level=level,
            log_type=type,
            keyword=keyword,
            limit=limit,
            order=order,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/runtime-logs/download")
def download_runtime_log_file(file: str = ""):
    """下载指定运行 .log 文件。"""
    try:
        fpath = get_runtime_logger().resolve_file_path(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(fpath, media_type="text/plain; charset=utf-8", filename=fpath.name)


@router.get("/runtime-logs/config")
def get_runtime_log_config() -> dict:
    """读取运行日志保留天数配置（默认 90 天）。"""
    return get_runtime_logger().get_config()


@router.put("/runtime-logs/config")
def update_runtime_log_config(payload: dict[str, Any]) -> dict:
    """更新运行日志保留天数（1..3650 天）。"""
    if "retention_days" not in payload:
        raise HTTPException(status_code=400, detail="缺少 retention_days 参数")
    try:
        return get_runtime_logger().set_retention_days(payload["retention_days"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/runtime-logs/cleanup")
def cleanup_runtime_log_files() -> dict:
    """按当前保留天数立即清理过期 .log 文件。"""
    return get_runtime_logger().cleanup_expired(force=True)
