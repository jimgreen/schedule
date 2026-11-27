from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from common.coordination import initial_runtime_state
from common.sample_data import default_case
from common.schemas import (
    CaseData,
    ControlEvent,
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


def ensure_case() -> CaseData:
    case = store.load_case()
    if case is None:
        case = default_case()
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
def get_case() -> dict:
    return ensure_case().model_dump(mode="json")


@router.put("/case")
def put_case(case: CaseData) -> dict:
    store.save_case(case)
    _event("case_updated", detail="秦岭站风-光-氢-储-柴-荷资产与预测已更新")
    return case.model_dump(mode="json")


@router.post("/case/reset")
def reset_case() -> dict:
    case = default_case()
    store.save_case(case)
    rt = initial_runtime_state(case)
    store.save_runtime_state(rt)
    _event("case_reset", detail="已恢复南极秦岭站默认高比例新能源算例与初始设备状态")
    return case.model_dump(mode="json")


@router.get("/runtime-state")
def get_runtime_state() -> dict:
    case = ensure_case()
    return ensure_runtime_state(case).model_dump(mode="json")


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

    try:
        if normalized == "weekly":
            planner = WeeklyPlanner(case, solver_name=request.solver, solver_settings=settings)
            rt = request.runtime_state or (ensure_runtime_state(case) if request.use_runtime_state else None)
            result = planner.run(runtime_state=rt, forecast_override=request.forecast_override)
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
            )
            if result.terminal_state is not None and request.use_runtime_state:
                store.save_runtime_state(result.terminal_state)
    except SolverUnavailable as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"MILP 求解失败: {exc}") from exc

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
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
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
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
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
    """大屏主页面聚合快照接口：一次返回全站配置、实时态、求解器及三层最新计划。"""
    case = ensure_case()
    rt = ensure_runtime_state(case)
    ctrl = store.control_state()
    latest_weekly = store.list_plans("weekly", limit=1)
    latest_daily = store.list_plans("daily", limit=1)
    latest_hourly = store.list_plans("hourly", limit=1)
    return {
        "station": case.station_name,
        "case": case.model_dump(mode="json"),
        "runtime_state": rt.model_dump(mode="json"),
        "control": ctrl.model_dump(mode="json"),
        "solvers": {name: info.__dict__ for name, info in SolverFactory.catalog().items()},
        "plans": {
            "weekly": latest_weekly[0].model_dump(mode="json") if latest_weekly else None,
            "daily": latest_daily[0].model_dump(mode="json") if latest_daily else None,
            "hourly": latest_hourly[0].model_dump(mode="json") if latest_hourly else None,
        },
        "generated_at": _now(),
    }
