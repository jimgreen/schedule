from __future__ import annotations

import asyncio
import functools
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Callable, Literal, TypeVar

from fastapi import HTTPException
from mcp.server.fastmcp import FastMCP
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from api import routes as api_routes
from common.coordination import initial_runtime_state
from common.module_modes import (
    compare_module_modes,
    default_modes_for_module,
    ensure_module_modes,
    execute_module_mode,
    validate_algo_params,
)
from common.rtdb_adapter import inspect_rtdb_database, rtdb_read_rows
from common.runtime_log import _parse_retention_days, get_runtime_logger
from common.schemas import (
    CaseData,
    ControlEvent,
    ModuleLogEntry,
    ModuleModeCreateRequest,
    ModuleName,
    PlanRequest,
    RollingSimRequest,
)
from common.solvers import SolverFactory

# 工具安全注解预设（遵循 MCP ToolAnnotations 标准，便于 AI 与网关区分只读、计算与高危控机操作）
READ_ONLY_ANNOT = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)
COMPUTE_ANNOT = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=False,
    idempotentHint=False,
    openWorldHint=False,
)
WRITE_CONFIG_ANNOT = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)
HIGH_RISK_CONTROL_ANNOT = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=True,
    idempotentHint=False,
    openWorldHint=False,
)

ModuleLiteral = Literal["weekly", "daily", "intraday"]
TierLiteral = Literal["weekly", "daily", "hourly"]
ControlActionLiteral = Literal["pause", "resume", "publish", "execute", "rollback"]
DbKeyLiteral = Literal["schedule", "model", "renewgen", "load", "weather"]
SyncScopeLiteral = Literal["all", "assets", "security"]

_T = TypeVar("_T")
_ALLOWED_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR"}


def _normalize_query_level(level: str | None) -> str:
    """校验并规整运行日志级别过滤参数（支持 INFO / WARNING / ERROR 或留空）。"""
    raw = str(level or "").strip().upper()
    if raw in {"", "ALL"}:
        return ""
    if raw == "WARN":
        return "WARNING"
    if raw in {"CRITICAL", "FATAL"}:
        return "ERROR"
    if raw in _ALLOWED_LOG_LEVELS:
        return raw
    raise ValueError("level 仅支持 INFO / WARNING / ERROR（或留空表示全部）")


def _split_filename_filter(filename: str | None) -> tuple[str, str]:
    """区分精确 .log 文件名与模糊名称子串，并拦截路径穿越字符。"""
    clean = str(filename or "").strip()
    if not clean:
        return "", ""
    if "/" in clean or "\\" in clean or ".." in clean:
        raise ValueError("无效的日志文件名")
    if clean.lower().endswith(".log"):
        return clean, ""
    return "", clean
# 读写分离专用线程池：64 路轻量 I/O 与 8 路重型 MILP 求解物理隔离，彻底杜绝同步工具阻塞主事件循环
_MCP_IO_EXECUTOR = ThreadPoolExecutor(max_workers=64, thread_name_prefix="mcp-io-worker")
_MCP_SOLVE_EXECUTOR = ThreadPoolExecutor(max_workers=8, thread_name_prefix="mcp-milp-worker")


async def _run_io(fn: Callable[..., _T], *args: Any, **kwargs: Any) -> _T:
    """在 64 线程只读/轻写工作池中异步执行，确保不阻塞 Uvicorn/FastMCP 主事件循环。"""
    loop = asyncio.get_running_loop()
    call = functools.partial(fn, *args, **kwargs) if (args or kwargs) else fn
    return await loop.run_in_executor(_MCP_IO_EXECUTOR, call)


async def _run_milp(fn: Callable[..., _T], *args: Any, **kwargs: Any) -> _T:
    """在独立 8 线程 MILP 求解工作池中异步执行重计算，防止长求解冻结其他 MCP 与 Web 请求。"""
    loop = asyncio.get_running_loop()
    call = functools.partial(fn, *args, **kwargs) if (args or kwargs) else fn
    return await loop.run_in_executor(_MCP_SOLVE_EXECUTOR, call)


def _summary_to_compact_plan(sm: dict[str, Any], kind_val: str) -> dict[str, Any]:
    """直接从 module_runs.summary_json 组装紧凑计划摘要（零 dispatch 反序列化）。"""
    em = sm.get("energy_metrics") or {}
    fs = sm.get("fuel_summary") or {}
    sr = sm.get("security_report") or {}
    total_load = em.get("total_load_kwh") or sm.get("total_load_kwh") or (
        float(em.get("total_demand_kwh", 0.0)) + float(em.get("total_flexible_load_kwh", 0.0))
    )
    return {
        "plan_id": sm.get("run_id"),
        "kind": kind_val,
        "status": sm.get("status"),
        "parent_plan_id": sm.get("parent_run_id"),
        "horizon_steps": sm.get("horizon_steps"),
        "interval_minutes": sm.get("interval_minutes"),
        "solver": sm.get("solver"),
        "elapsed_seconds": sm.get("elapsed_seconds"),
        "mip_gap": sm.get("mip_gap"),
        "total_load_kwh": total_load,
        "total_flexible_load_kwh": em.get("total_flexible_load_kwh"),
        "renewable_used_kwh": em.get("total_renewable_used_kwh", sm.get("renewable_used_kwh")),
        "curtailment_kwh": em.get("total_renewable_curtailed_kwh", sm.get("curtailment_kwh")),
        "renewable_penetration_pct": em.get("renewable_penetration_pct", sm.get("renewable_penetration_pct")),
        "renewable_utilization_pct": em.get("renewable_utilization_pct", sm.get("renewable_utilization_pct")),
        "zero_diesel_ratio_pct": em.get("zero_diesel_ratio_pct"),
        "hydrogen_produced_kg": em.get("hydrogen_produced_kg"),
        "fuel_cell_generation_kwh": em.get("fuel_cell_generation_kwh"),
        "diesel_generation_kwh": em.get("diesel_generation_kwh", sm.get("diesel_generation_kwh")),
        "diesel_liters": fs.get("total_liters", sm.get("diesel_liters")),
        "estimated_diesel_saved_liters": em.get("estimated_diesel_saved_liters"),
        "carbon_reduced_kg": em.get("carbon_reduced_kg"),
        "operating_cost_cny": em.get("operating_cost_cny", sm.get("operating_cost_cny")),
        "security_passed": sr.get("passed", sm.get("security_passed")),
        "security_violations": (sr.get("violations") or sm.get("security_violations") or [])[:6],
        "min_reserve_slack_kw": sr.get("min_reserve_slack_kw"),
        "min_grid_forming_slack_kw": sr.get("min_grid_forming_slack_kw"),
        "created_at": sm.get("created_at"),
    }


def _pick_compact_tier_plan(mod_name: str, kind_val: str) -> dict[str, Any] | None:
    """免 weather 扫描、免大 dispatch 反序列化地选取单层最新有效计划摘要。"""
    p_meta = api_routes.store.latest_plan_meta(kind_val)
    summaries = api_routes.store.list_module_run_summaries(mod_name, mode_id=None, limit=12)
    picked_sm = next((s for s in summaries if s.get("status") == "solved"), summaries[0] if summaries else None)

    use_module_run = False
    if picked_sm is not None:
        if p_meta is None:
            use_module_run = True
        elif picked_sm.get("status") == "solved" and p_meta.get("status") != "solved":
            use_module_run = True
        elif picked_sm.get("status") == p_meta.get("status") and str(picked_sm.get("created_at", "")) >= str(
            p_meta.get("created_at", "")
        ):
            use_module_run = True

    if use_module_run and picked_sm is not None:
        return _summary_to_compact_plan(picked_sm, kind_val)
    if p_meta is not None:
        plan_dict = api_routes.store.get_plan_dict(p_meta["plan_id"])
        if plan_dict is not None:
            return _plan_compact_summary(plan_dict)
    return None


def _build_tier_eval_brief(mod_name: str) -> dict[str, Any]:
    """轻量汇总单层多模式最新有效求解评价（零 case_data/dispatch 反序列化）。"""
    modes = api_routes.store.list_module_mode_briefs(mod_name)
    valid_items: list[dict[str, Any]] = []
    mode_briefs: list[dict[str, Any]] = []
    for m in modes:
        sm = api_routes.store.latest_module_run_summary(mod_name, m["mode_id"])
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


def _build_lightweight_overview() -> dict[str, Any]:
    """构建轻量全站调度总览（跳过 3 次 weather.db 扫描与重型 dispatch 序列化）。"""
    case = api_routes.store.load_case()
    if case is None:
        synced, _ = api_routes._sync_case_from_db_sources()
        if synced is not None:
            api_routes.store.save_case(synced)
            api_routes.store.save_runtime_state(initial_runtime_state(synced))
            case = synced

    ds_full = api_routes.forecast_reader.status_summary(
        api_routes.store.db_path,
        api_routes.model_reader.model_db,
        include_row_counts=False,
    )
    ds_compact = {
        k: {
            "path": v["path"],
            "exists": v["exists"],
            "storage_format": v["storage_format"],
            "table_count": len(v["tables"]),
        }
        for k, v in ds_full.items()
    }

    return {
        "station": case.station_name if case is not None else None,
        "generated_at": _now(),
        "islanded": case.grid.islanded if case is not None else None,
        "solvers": {
            k: {"available": info.available, "message": info.message}
            for k, info in SolverFactory.catalog().items()
        },
        "plans": {
            "weekly": _pick_compact_tier_plan("weekly", "weekly"),
            "daily": _pick_compact_tier_plan("daily", "daily"),
            "hourly": _pick_compact_tier_plan("intraday", "hourly"),
        },
        "evaluations": {
            "weekly": _build_tier_eval_brief("weekly"),
            "daily": _build_tier_eval_brief("daily"),
            "intraday": _build_tier_eval_brief("intraday"),
        },
        "module_controls": {
            m: api_routes.store.get_module_control(m).model_dump(mode="json")
            for m in ("weekly", "daily", "intraday")
        },
        "datasources": ds_compact,
    }


def _fetch_plan_dispatch_steps_sync(
    tier: TierLiteral,
    plan_id: str | None,
    offset: int,
    limit: int,
) -> dict[str, Any]:
    """按 plan_id 或 tier 精准读取单条计划的逐时切片，绝不触发全屏 dashboard_snapshot。"""
    safe_off = max(0, offset)
    safe_lim = max(1, min(limit, 96))

    if plan_id:
        plan_obj = api_routes.store.get_plan(plan_id)
        if plan_obj is not None:
            rows = plan_obj.dispatch
            return {
                "plan_id": plan_obj.plan_id,
                "tier": plan_obj.kind.value,
                "status": plan_obj.status,
                "total_steps": len(rows),
                "offset": safe_off,
                "limit": safe_lim,
                "steps": rows[safe_off : safe_off + safe_lim],
            }
        mod_run = api_routes.store.get_module_run(plan_id)
        if mod_run is not None:
            rows = mod_run.dispatch
            return {
                "plan_id": mod_run.run_id,
                "source": "module_runs",
                "module": mod_run.module.value,
                "mode_id": mod_run.mode_id,
                "status": mod_run.status,
                "total_steps": len(rows),
                "offset": safe_off,
                "limit": safe_lim,
                "steps": rows[safe_off : safe_off + safe_lim],
            }
        return {"found": False, "message": f"未找到计划 (tier={tier}, plan_id={plan_id})"}

    mod_name = "intraday" if tier == "hourly" else tier
    p_meta = api_routes.store.latest_plan_meta(tier)
    summaries = api_routes.store.list_module_run_summaries(mod_name, mode_id=None, limit=12)
    picked_sm = next((s for s in summaries if s.get("status") == "solved"), summaries[0] if summaries else None)

    use_module_run = False
    if picked_sm is not None:
        if p_meta is None:
            use_module_run = True
        elif picked_sm.get("status") == "solved" and p_meta.get("status") != "solved":
            use_module_run = True
        elif picked_sm.get("status") == p_meta.get("status") and str(picked_sm.get("created_at", "")) >= str(
            p_meta.get("created_at", "")
        ):
            use_module_run = True

    if use_module_run and picked_sm is not None:
        mod_run = api_routes.store.get_module_run(picked_sm["run_id"])
        if mod_run is not None:
            rows = mod_run.dispatch
            return {
                "plan_id": mod_run.run_id,
                "tier": tier,
                "status": mod_run.status,
                "total_steps": len(rows),
                "offset": safe_off,
                "limit": safe_lim,
                "steps": rows[safe_off : safe_off + safe_lim],
            }

    if p_meta is not None:
        plan_dict = api_routes.store.get_plan_dict(p_meta["plan_id"])
        if plan_dict is not None:
            rows = plan_dict.get("dispatch") or []
            return {
                "plan_id": plan_dict.get("plan_id"),
                "tier": plan_dict.get("kind") or tier,
                "status": plan_dict.get("status"),
                "total_steps": len(rows),
                "offset": safe_off,
                "limit": safe_lim,
                "steps": rows[safe_off : safe_off + safe_lim],
            }

    return {"found": False, "message": f"未找到计划 (tier={tier}, plan_id={plan_id})"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_mod(module: str) -> ModuleName:
    try:
        return ModuleName(module)
    except ValueError as exc:
        raise ValueError(f"未知调度模块 '{module}'，允许值: weekly / daily / intraday") from exc


def _confirm_gate(tool_name: str, target: str, impact: str) -> dict[str, Any]:
    """高危写/控机操作未显式确认时的标准阻断响应，防止 AI 静默误操作。"""
    return {
        "status": "confirmation_required",
        "risk_level": "high_risk_control",
        "tool": tool_name,
        "target": target,
        "impact": impact,
        "instruction": "此为高危写/控机操作。请向用户确认影响范围后，再次调用本工具并显式传入 confirm=true 执行。",
    }


def _plan_compact_summary(plan: dict[str, Any] | None) -> dict[str, Any] | None:
    """将完整 PlanResult 压缩为适合大模型阅读的紧凑摘要（剔除巨型逐时 dispatch）。"""
    if not plan:
        return None
    em = plan.get("energy_metrics") or {}
    fs = plan.get("fuel_summary") or {}
    sr = plan.get("security_report") or {}
    sol = plan.get("solver_report") or {}
    return {
        "plan_id": plan.get("plan_id"),
        "kind": plan.get("kind"),
        "status": plan.get("status"),
        "parent_plan_id": plan.get("parent_plan_id"),
        "horizon_steps": plan.get("horizon_steps"),
        "interval_minutes": plan.get("interval_minutes"),
        "solver": sol.get("solver"),
        "elapsed_seconds": sol.get("elapsed_seconds"),
        "mip_gap": sol.get("mip_gap"),
        "total_load_kwh": em.get("total_load_kwh") or (
            float(em.get("total_demand_kwh", 0.0)) + float(em.get("total_flexible_load_kwh", 0.0))
        ),
        "total_flexible_load_kwh": em.get("total_flexible_load_kwh"),
        "renewable_used_kwh": em.get("total_renewable_used_kwh"),
        "curtailment_kwh": em.get("total_renewable_curtailed_kwh"),
        "renewable_penetration_pct": em.get("renewable_penetration_pct"),
        "renewable_utilization_pct": em.get("renewable_utilization_pct"),
        "zero_diesel_ratio_pct": em.get("zero_diesel_ratio_pct"),
        "hydrogen_produced_kg": em.get("hydrogen_produced_kg"),
        "fuel_cell_generation_kwh": em.get("fuel_cell_generation_kwh"),
        "diesel_generation_kwh": em.get("diesel_generation_kwh"),
        "diesel_liters": fs.get("total_liters"),
        "estimated_diesel_saved_liters": em.get("estimated_diesel_saved_liters"),
        "carbon_reduced_kg": em.get("carbon_reduced_kg"),
        "operating_cost_cny": em.get("operating_cost_cny"),
        "security_passed": sr.get("passed"),
        "security_violations": (sr.get("violations") or [])[:6],
        "min_reserve_slack_kw": sr.get("min_reserve_slack_kw"),
        "min_grid_forming_slack_kw": sr.get("min_grid_forming_slack_kw"),
        "created_at": plan.get("created_at"),
    }


def _forecast_brief(fc: dict[str, Any] | None) -> dict[str, Any]:
    """提取风/光/荷预测序列的统计摘要，避免将 168 步大数组直接塞入上下文。"""
    if not fc:
        return {}
    out: dict[str, Any] = {
        "steps": fc.get("steps"),
        "interval_minutes": fc.get("interval_minutes"),
        "source": fc.get("source"),
    }
    for key in ("wind_kw", "pv_kw", "demand_kw"):
        arr = [float(v) for v in (fc.get(key) or [])]
        if arr:
            out[key] = {
                "count": len(arr),
                "min": round(min(arr), 2),
                "avg": round(sum(arr) / len(arr), 2),
                "max": round(max(arr), 2),
            }
    return out


def create_mcp_server() -> FastMCP:
    """构建南极秦岭站微电网 MILP 调度平台标准 MCP 服务实例。"""
    server = FastMCP(
        name="qinling-microgrid-schedule",
        instructions=(
            "南极秦岭站高比例新能源微电网三层协同 MILP 调度平台 MCP 服务。"
            "所有数据 100% 源自站区五大 RTDB/SQLite 数据库（devices/renewgen/load/weather/schedule），"
            "严格执行 HiGHS/CPLEX/CBC MILP 求解并带有孤岛旋转备用与构网安全校核。"
            "所有工具均带 `schedule_` 前缀：只读查询可直接调用；凡标注 `[高危写/控机操作]` 的工具"
            "均内置 `confirm=true` 安全门禁，调用前务必先向用户说明影响范围并获确认。"
        ),
        streamable_http_path="/",
        json_response=True,
        stateless_http=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )

    # =========================================================================
    # A. 只读状态与数据源工具（readOnlyHint=True）
    # =========================================================================

    @server.tool(
        name="schedule_system_overview",
        title="获取微电网调度全站总览与三层评价",
        description="只读查询全站调度状态、可用 MILP 求解器、周前/日前/日内最新有效计划汇总、三层多模式最优节油对比、独立控制状态及五大数据库在线状态。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_system_overview() -> dict[str, Any]:
        return await _run_io(_build_lightweight_overview)

    @server.tool(
        name="schedule_datasources_status",
        title="诊断五大 RTDB/SQLite 数据库状态",
        description="只读检查电网模型库(devices.db)、新能源预测库(renewgen.db)、负荷预测库(load.db)、气象库(weather.db)与调度主库(schedule.db)的路径、存在性、格式与表清单。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_datasources_status() -> dict[str, Any]:
        return await _run_io(api_routes.datasources_status)

    @server.tool(
        name="schedule_station_model_get",
        title="读取站区电网设备模型与安全边界",
        description="只读获取当前 schedule.db 中保存的秦岭站微电网设备台账（风电、光伏、柴油机及分段油耗曲线、储能电池、氢系统、柔性负荷）与孤岛安全约束参数。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_station_model_get() -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            case = api_routes.store.load_case()
            if case is None:
                return {"loaded": False, "message": "schedule.db 暂无站区电网模型，可先调用 schedule_model_sync_from_db 同步。"}
            return {"loaded": True, "case": case.model_dump(mode="json")}

        return await _run_io(_sync)

    @server.tool(
        name="schedule_runtime_state_get",
        title="读取当前实时设备运行初态",
        description="只读获取当前全站实时运行状态快照，包含各储能电池 SOC、储氢罐余量(kg)、柴发启停与当前出力(kW)。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_runtime_state_get() -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            rt = api_routes.store.load_runtime_state()
            if rt is None:
                return {"loaded": False, "runtime_state": None}
            return {"loaded": True, "runtime_state": rt.model_dump(mode="json")}

        return await _run_io(_sync)

    @server.tool(
        name="schedule_plan_dispatch_steps",
        title="分页读取调度计划逐时明细",
        description="只读分页查询指定计划 ID 或层级(weekly/daily/hourly)的逐时调度指令（风光实发、柴发出力与油耗、电池充放与SOC、电解槽/燃料电池与储氢、柔性负荷、旋转备用），默认每页 24 步。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_plan_dispatch_steps(
        tier: TierLiteral = "weekly",
        plan_id: str | None = None,
        offset: int = 0,
        limit: int = 24,
    ) -> dict[str, Any]:
        return await _run_io(_fetch_plan_dispatch_steps_sync, tier, plan_id, offset, limit)

    @server.tool(
        name="schedule_mode_list",
        title="列出模块全部计算模式及跑分摘要",
        description="只读列出周前(weekly)、日前(daily)或日内(intraday)下的全部隔离计算模式及其最新有效求解评价（柴油消耗、渗透率、消纳率、成本、跨层衔接与安全状态）。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_mode_list(module: ModuleLiteral) -> dict[str, Any]:
        return await _run_io(api_routes.list_module_modes, module)

    @server.tool(
        name="schedule_mode_get",
        title="查看单个计算模式详细参数与预测摘要",
        description="只读获取指定模块下某计算模式的算法参数、安全边界、设备统计及风/光/荷预测统计摘要（默认不返回巨型逐时数组）。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_mode_get(
        module: ModuleLiteral,
        mode_id: str,
        include_forecast_series: bool = False,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            mod = _parse_mod(module)
            ensure_module_modes(api_routes.store, mod)
            mode = api_routes.store.get_module_mode(mod.value, mode_id)
            if mode is None:
                raise ValueError(f"未找到计算模式: {module}/{mode_id}")
            latest_sm = api_routes.store.latest_module_run_summary(mod.value, mode_id)
            c = mode.case_data
            return {
                "module": mod.value,
                "mode_id": mode.mode_id,
                "name": mode.name,
                "description": mode.description,
                "algo_params": mode.algo_params,
                "security": c.security.model_dump(mode="json"),
                "islanded": c.grid.islanded,
                "fuel_price_per_liter": c.fuel_price_per_liter,
                "asset_counts": {
                    "generators": len(c.generators),
                    "batteries": len(c.batteries),
                    "hydrogen_systems": len(c.hydrogen_systems),
                    "renewables": len(c.renewables),
                    "flexible_loads": len(c.flexible_loads),
                },
                "forecast_summary": _forecast_brief(mode.input_forecast),
                "input_forecast": mode.input_forecast if include_forecast_series else None,
                "latest_run_summary": latest_sm,
                "updated_at": mode.updated_at,
            }

        return await _run_io(_sync)

    @server.tool(
        name="schedule_mode_compare",
        title="多计算模式横向对比与节油评价",
        description="只读对比指定模块(weekly/daily/intraday)下多套计算模式的最新有效求解结果，输出相对基准模式的节油量(ΔL)、节油率(%)、弃电、成本、柔性负荷及最优方案评价结论。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_mode_compare(
        module: ModuleLiteral,
        mode_ids: list[str] | None = None,
        baseline_mode_id: str | None = None,
        include_series: bool = False,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            mod = _parse_mod(module)
            res = compare_module_modes(api_routes.store, mod, mode_ids=mode_ids, baseline_mode_id=baseline_mode_id)
            if not include_series:
                res = dict(res)
                res.pop("series", None)
            return res

        return await _run_io(_sync)

    @server.tool(
        name="schedule_control_status",
        title="查询三层调度独立控制状态",
        description="只读查看周前、日前、日内三层各自独立的自动运行开关(auto_enabled)、当前活跃模式、已发布及已执行运行号。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_control_status(module: ModuleLiteral | None = None) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            if module is not None:
                mod = _parse_mod(module)
                return api_routes.store.get_module_control(mod.value).model_dump(mode="json")
            return {
                m: api_routes.store.get_module_control(m).model_dump(mode="json")
                for m in ("weekly", "daily", "intraday")
            }

        return await _run_io(_sync)

    @server.tool(
        name="schedule_logs_list",
        title="查询模块计算与控制审计日志",
        description="只读按模块、计算模式与日志级别(INFO/WARN/ERROR)查询最新求解步骤与运维审计日志。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_logs_list(
        module: ModuleLiteral,
        mode_id: str | None = None,
        level: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            mod = _parse_mod(module)
            capped = max(1, min(limit, 300))
            logs = api_routes.store.list_module_logs(mod.value, mode_id=mode_id, limit=capped)
            if level:
                lv = level.upper()
                logs = [x for x in logs if x.level.upper() == lv]
            return {
                "module": mod.value,
                "count": len(logs),
                "logs": [x.model_dump(mode="json") for x in logs],
            }

        return await _run_io(_sync)

    @server.tool(
        name="schedule_runtime_logs_list",
        title="列出按天运行日志文件",
        description="只读列出调度平台按天滚动存储的运行日志文件（.log）清单，支持按日期（YYYY-MM-DD）和文件名子串过滤。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_runtime_logs_list(
        date: str = "",
        filename: str = "",
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            rlog = get_runtime_logger()
            assert rlog is not None
            return rlog.list_files(date_str=str(date or "").strip(), name_filter=str(filename or "").strip())

        return await _run_io(_sync)

    @server.tool(
        name="schedule_runtime_logs_query",
        title="查询按天运行日志内容",
        description="只读查询指定日期或文件中的按天运行日志内容，支持关键字、日志级别（INFO/WARNING/ERROR）与返回条数上限过滤。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_runtime_logs_query(
        date: str = "",
        filename: str = "",
        keyword: str = "",
        level: str = "",
        limit: int = 200,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            file_name_arg, name_filter_arg = _split_filename_filter(filename)
            norm_level = _normalize_query_level(level)
            max_n = max(1, min(5000, int(limit)))
            rlog = get_runtime_logger()
            assert rlog is not None
            return rlog.read_logs(
                file_name=file_name_arg,
                date_str=str(date or "").strip(),
                name_filter=name_filter_arg,
                level=norm_level,
                keyword=str(keyword or "").strip(),
                limit=max_n,
            )

        return await _run_io(_sync)

    @server.tool(
        name="schedule_runtime_log_retention_get",
        title="获取运行日志保留策略",
        description="只读获取调度平台按天运行日志的当前保留天数、日志目录与默认保留天数。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_runtime_log_retention_get() -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            rlog = get_runtime_logger()
            assert rlog is not None
            return rlog.get_config()

        return await _run_io(_sync)

    @server.tool(
        name="schedule_rtdb_tables",
        title="列出 RTDB/SQLite 数据库表清单",
        description="只读检查指定数据库(schedule/model/renewgen/load/weather)内全部表名、行数与存储格式。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_rtdb_tables(db: DbKeyLiteral = "schedule") -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            _, path = api_routes._resolve_db_path(db)
            return inspect_rtdb_database(path)

        return await _run_io(_sync)

    @server.tool(
        name="schedule_rtdb_read",
        title="分页读取 RTDB/SQLite 原生数据表",
        description="只读查询指定数据库中的原生表行记录（例如 schedule 库的 schedule_dispatch_intervals 调度宽表，支持 order_by/descending/limit）。",
        annotations=READ_ONLY_ANNOT,
        meta={"module": "schedule", "risk_level": "read", "requires_confirm": False},
    )
    async def schedule_rtdb_read(
        table: str,
        db: DbKeyLiteral = "schedule",
        order_by: str | None = None,
        descending: bool = False,
        limit: int = 30,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            key, path = api_routes._resolve_db_path(db)
            rows = rtdb_read_rows(
                path,
                table,
                order_by=order_by,
                descending=descending,
                limit=max(1, min(limit, 200)),
            )
            return {"db": key, "table": table, "count": len(rows), "rows": rows}

        return await _run_io(_sync)

    # =========================================================================
    # B. 严格 MILP 调度求解与隔离仿真工具（COMPUTE_ANNOT）
    # =========================================================================

    @server.tool(
        name="schedule_plan_solve",
        title="求解单层严格 MILP 调度计划",
        description="调用严格 MILP 求解器(highs/cplex/cbc)计算周前(weekly)、日前(daily)或日内(hourly)调度计划并落库，自动完成孤岛旋转备用与构网安全校核。",
        annotations=COMPUTE_ANNOT,
        meta={"module": "schedule", "risk_level": "compute", "requires_confirm": False},
    )
    async def schedule_plan_solve(
        tier: TierLiteral,
        solver: Literal["highs", "cplex", "cbc"] = "highs",
        mip_gap: float = 0.02,
        time_limit_seconds: int = 45,
        day_index: int = 0,
        use_runtime_state: bool = True,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            req = PlanRequest(
                solver=solver,
                mip_gap=mip_gap,
                time_limit_seconds=time_limit_seconds,
                day_index=day_index,
                use_runtime_state=use_runtime_state,
            )
            try:
                plan = api_routes.solve_plan(tier, req)
            except HTTPException as exc:
                raise ValueError(exc.detail) from exc
            return _plan_compact_summary(plan) or plan

        return await _run_milp(_sync)

    @server.tool(
        name="schedule_cascade_solve",
        title="一键执行周前→日前→日内三层联动求解",
        description="依次执行周前(168×1h) → 日前(96×15m) → 日内(16×15m→1)严格 MILP 协同求解，自动传递跨层储氢与 SOC 引导边界，返回三层核心指标与衔接状态。",
        annotations=COMPUTE_ANNOT,
        meta={"module": "schedule", "risk_level": "compute", "requires_confirm": False},
    )
    async def schedule_cascade_solve(
        solver: Literal["highs", "cplex", "cbc"] = "highs",
        mip_gap: float = 0.02,
        time_limit_seconds: int = 45,
        day_index: int = 0,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            req = PlanRequest(
                solver=solver,
                mip_gap=mip_gap,
                time_limit_seconds=time_limit_seconds,
                day_index=day_index,
                use_runtime_state=True,
            )
            try:
                res = api_routes.solve_cascade(req)
            except HTTPException as exc:
                raise ValueError(exc.detail) from exc
            return {
                "weekly": _plan_compact_summary(res.get("weekly")),
                "daily": _plan_compact_summary(res.get("daily")),
                "hourly": _plan_compact_summary(res.get("hourly")),
                "coordination_chain": {
                    "daily_parent_plan_id": (res.get("daily") or {}).get("parent_plan_id"),
                    "hourly_parent_plan_id": (res.get("hourly") or {}).get("parent_plan_id"),
                },
            }

        return await _run_milp(_sync)

    @server.tool(
        name="schedule_intraday_simulate",
        title="执行日内多步滚动闭环抗扰仿真",
        description="执行日内多步滚动 MILP 闭环仿真（支持注入风电骤降/阵风扰动如 wind_perturbation_pct=-0.20），检验极端工况下的柴油消耗、构网稳定与旋转备用安全。",
        annotations=COMPUTE_ANNOT,
        meta={"module": "schedule", "risk_level": "compute", "requires_confirm": False},
    )
    async def schedule_intraday_simulate(
        rolling_steps: int = 8,
        wind_perturbation_pct: float = 0.0,
        solver: Literal["highs", "cplex", "cbc"] = "highs",
        mip_gap: float = 0.02,
        time_limit_seconds: int = 30,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            req = RollingSimRequest(
                rolling_steps=max(1, min(rolling_steps, 32)),
                wind_perturbation_pct=wind_perturbation_pct,
                solver=solver,
                mip_gap=mip_gap,
                time_limit_seconds=time_limit_seconds,
            )
            try:
                sim = api_routes.simulate_intraday_rolling(req)
            except HTTPException as exc:
                raise ValueError(exc.detail) from exc
            em = sim.get("energy_metrics") or {}
            fs = sim.get("fuel_summary") or {}
            return {
                "simulation_id": sim.get("simulation_id"),
                "rolling_steps": sim.get("rolling_steps"),
                "wind_perturbation_pct": wind_perturbation_pct,
                "diesel_liters": fs.get("total_liters"),
                "renewable_penetration_pct": em.get("renewable_penetration_pct"),
                "renewable_utilization_pct": em.get("renewable_utilization_pct"),
                "curtailment_kwh": em.get("total_renewable_curtailed_kwh"),
                "operating_cost_cny": em.get("operating_cost_cny"),
                "final_state": sim.get("final_state"),
            }

        return await _run_milp(_sync)

    @server.tool(
        name="schedule_mode_clone",
        title="克隆新建隔离计算模式",
        description="从现有计算模式克隆创建一套完全隔离的新方案（用于压测、策略对比与参数实验，不干扰生产方案）。",
        annotations=COMPUTE_ANNOT,
        meta={"module": "schedule", "risk_level": "write_isolated", "requires_confirm": False},
    )
    async def schedule_mode_clone(
        module: ModuleLiteral,
        mode_id: str,
        name: str,
        description: str = "",
        clone_from_mode_id: str | None = None,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            req = ModuleModeCreateRequest(
                mode_id=mode_id,
                name=name,
                description=description,
                clone_from_mode_id=clone_from_mode_id,
            )
            try:
                created = api_routes.create_module_mode(module, req)
            except HTTPException as exc:
                raise ValueError(exc.detail) from exc
            return {
                "status": "created",
                "module": module,
                "mode_id": created.get("mode_id"),
                "name": created.get("name"),
                "description": created.get("description"),
            }

        return await _run_io(_sync)

    @server.tool(
        name="schedule_mode_run",
        title="运行指定计算模式严格 MILP 求解",
        description="对指定模块下的某计算模式执行严格 MILP 求解并落库，返回负荷、绿电、柔性负荷、柴油消耗、运行成本、安全校核及跨层衔接误差。",
        annotations=COMPUTE_ANNOT,
        meta={"module": "schedule", "risk_level": "compute", "requires_confirm": False},
    )
    async def schedule_mode_run(module: ModuleLiteral, mode_id: str) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            mod = _parse_mod(module)
            ensure_module_modes(api_routes.store, mod)
            if api_routes.store.get_module_mode(mod.value, mode_id) is None:
                raise ValueError(f"未找到计算模式: {module}/{mode_id}")
            rec = execute_module_mode(api_routes.store, mod, mode_id)
            em = rec.energy_metrics
            return {
                "run_id": rec.run_id,
                "module": rec.module.value,
                "mode_id": rec.mode_id,
                "mode_name": rec.mode_name,
                "status": rec.status,
                "parent_run_id": rec.parent_run_id,
                "solver": rec.solver,
                "elapsed_seconds": rec.elapsed_seconds,
                "total_load_kwh": em.total_load_kwh or (em.total_demand_kwh + em.total_flexible_load_kwh),
                "total_flexible_load_kwh": em.total_flexible_load_kwh,
                "renewable_used_kwh": em.total_renewable_used_kwh,
                "curtailment_kwh": em.total_renewable_curtailed_kwh,
                "renewable_penetration_pct": em.renewable_penetration_pct,
                "renewable_utilization_pct": em.renewable_utilization_pct,
                "zero_diesel_ratio_pct": em.zero_diesel_ratio_pct,
                "diesel_liters": rec.fuel_summary.total_liters,
                "operating_cost_cny": em.operating_cost_cny,
                "security_passed": rec.security_report.passed,
                "security_violations": rec.security_report.violations[:6],
                "coordination_metrics": rec.coordination_metrics,
            }

        return await _run_milp(_sync)

    # =========================================================================
    # C. 写配置与高危写/控机类工具（明确标注 + 高危门禁 confirm=True）
    # =========================================================================

    @server.tool(
        name="schedule_mode_update",
        title="[写配置] 修改计算模式算法、安全与预测缩放参数",
        description="[写配置] 更新指定计算模式的名称、算法开关(enable_hydrogen/enable_battery/enable_flexible_load/follow_parent)、安全边界(备用比/构网占比/弃电惩罚)、柴油价格或按比例缩放风电/光伏/负荷预测曲线（如 wind_scale=0.7 模拟风电减发 30%）。",
        annotations=WRITE_CONFIG_ANNOT,
        meta={"module": "schedule", "risk_level": "write", "requires_confirm": False},
    )
    async def schedule_mode_update(
        module: ModuleLiteral,
        mode_id: str,
        name: str | None = None,
        description: str | None = None,
        algo_params_patch: dict[str, Any] | None = None,
        security_patch: dict[str, Any] | None = None,
        fuel_price_per_liter: float | None = None,
        wind_scale: float | None = None,
        pv_scale: float | None = None,
        demand_scale: float | None = None,
    ) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            mod = _parse_mod(module)
            ensure_module_modes(api_routes.store, mod)
            existing = api_routes.store.get_module_mode(mod.value, mode_id)
            if existing is None:
                raise ValueError(f"未找到计算模式: {module}/{mode_id}")

            next_algo = dict(existing.algo_params or {})
            if algo_params_patch:
                next_algo.update(algo_params_patch)
            next_algo = validate_algo_params(mod, next_algo)

            c_dump = existing.case_data.model_dump(mode="json")
            if fuel_price_per_liter is not None:
                if fuel_price_per_liter < 0:
                    raise ValueError("fuel_price_per_liter 必须 >= 0")
                c_dump["fuel_price_per_liter"] = float(fuel_price_per_liter)
                for g in c_dump.get("generators") or []:
                    g["fuel_price_per_liter"] = float(fuel_price_per_liter)

            if security_patch:
                sec = dict(c_dump.get("security") or {})
                sec.update(security_patch)
                c_dump["security"] = sec
                if "renewable_curtailment_penalty" in security_patch:
                    next_algo["curtailment_penalty"] = float(security_patch["renewable_curtailment_penalty"])

            fc = json.loads(json.dumps(existing.input_forecast))
            for field, scale in (("wind_kw", wind_scale), ("pv_kw", pv_scale), ("demand_kw", demand_scale)):
                if scale is not None:
                    if scale < 0 or scale > 5.0:
                        raise ValueError(f"{field} 缩放系数超出合理范围 [0, 5.0]: {scale}")
                    fc[field] = [round(max(0.0, float(v) * float(scale)), 3) for v in (fc.get(field) or [])]

            updated = existing.model_copy(
                update={
                    "name": name.strip() if name else existing.name,
                    "description": description.strip() if description is not None else existing.description,
                    "algo_params": next_algo,
                    "case_data": CaseData.model_validate(c_dump),
                    "input_forecast": fc,
                    "updated_at": _now(),
                }
            )
            api_routes.store.save_module_mode(updated)
            api_routes.store.add_module_log(
                ModuleLogEntry(
                    module=mod,
                    mode_id=mode_id,
                    level="INFO",
                    event="mcp_mode_updated",
                    message=f"[MCP] 更新模式 {updated.name} 参数/预测",
                    created_at=_now(),
                )
            )
            return {
                "status": "updated",
                "module": mod.value,
                "mode_id": updated.mode_id,
                "name": updated.name,
                "algo_params": updated.algo_params,
                "forecast_summary": _forecast_brief(updated.input_forecast),
            }

        return await _run_io(_sync)

    @server.tool(
        name="schedule_runtime_log_retention_set",
        title="[写配置] 设置运行日志保留天数并清理过期日志",
        description="[写配置] 设置调度平台按天运行日志保留天数（1..3650）并立即扫描删除已过期的 .log 文件。",
        annotations=ToolAnnotations(
            readOnlyHint=False,
            destructiveHint=True,
            idempotentHint=True,
            openWorldHint=False,
        ),
        meta={"module": "schedule", "risk_level": "write", "requires_confirm": False},
    )
    async def schedule_runtime_log_retention_set(retention_days: int) -> dict[str, Any]:
        def _sync() -> dict[str, Any]:
            days = _parse_retention_days(retention_days)
            rlog = get_runtime_logger()
            assert rlog is not None
            cfg = rlog.set_retention_days(days)
            cleanup = rlog.cleanup_expired(force=True)
            return {
                **cfg,
                "cleanup": cleanup,
                "removed_files": cleanup.get("removed_files", 0),
                "freed_bytes": cleanup.get("freed_bytes", 0),
            }

        return await _run_io(_sync)

    @server.tool(
        name="schedule_mode_reset",
        title="[高危写操作] 重置单个计算模式至默认初值",
        description="[高危写操作] 覆盖重置指定计算模式的设备参数、预测曲线、算法参数与初态为默认值，当前自定义改动将丢失。必须显式传入 confirm=true 才会执行。",
        annotations=HIGH_RISK_CONTROL_ANNOT,
        meta={"module": "schedule", "risk_level": "high_risk_control", "requires_confirm": True},
    )
    async def schedule_mode_reset(
        module: ModuleLiteral,
        mode_id: str,
        confirm: bool = False,
    ) -> dict[str, Any]:
        if not confirm:
            return _confirm_gate(
                "schedule_mode_reset",
                f"{module}/{mode_id}",
                "将把该模式的预测曲线、设备参数、安全边界与实时初态恢复为默认初值，现有自定义配置将被覆盖。",
            )

        def _sync() -> dict[str, Any]:
            try:
                res = api_routes.reset_module_mode(module, mode_id)
            except HTTPException as exc:
                raise ValueError(exc.detail) from exc
            return {"status": "reset", "module": module, "mode_id": res.get("mode_id"), "name": res.get("name")}

        return await _run_io(_sync)

    @server.tool(
        name="schedule_mode_delete",
        title="[高危写操作] 永久删除指定计算模式",
        description="[高危写操作] 永久删除指定模块下的某计算模式（每个模块至少保留 1 套模式防删空）。必须显式传入 confirm=true 才会执行。",
        annotations=HIGH_RISK_CONTROL_ANNOT,
        meta={"module": "schedule", "risk_level": "high_risk_control", "requires_confirm": True},
    )
    async def schedule_mode_delete(
        module: ModuleLiteral,
        mode_id: str,
        confirm: bool = False,
    ) -> dict[str, Any]:
        if not confirm:
            return _confirm_gate(
                "schedule_mode_delete",
                f"{module}/{mode_id}",
                "将永久删除该计算模式配置，删除后不可恢复。",
            )

        def _sync() -> dict[str, Any]:
            try:
                return api_routes.delete_module_mode(module, mode_id)
            except HTTPException as exc:
                raise ValueError(exc.detail) from exc

        return await _run_io(_sync)

    @server.tool(
        name="schedule_model_sync_from_db",
        title="[高危写操作] 从电网模型库覆盖同步全站模型",
        description="[高危写操作] 从 devices.db 读取真实电网设备台账并覆盖写入 schedule.db，同时重置全站实时初态。必须显式传入 confirm=true 才会执行。",
        annotations=HIGH_RISK_CONTROL_ANNOT,
        meta={"module": "schedule", "risk_level": "high_risk_control", "requires_confirm": True},
    )
    async def schedule_model_sync_from_db(confirm: bool = False) -> dict[str, Any]:
        if not confirm:
            return _confirm_gate(
                "schedule_model_sync_from_db",
                "schedule.db (全站基准模型与实时初态)",
                "将用 devices.db 覆盖 schedule.db 中的全站模型并重置设备实时运行初态。",
            )

        def _sync() -> dict[str, Any]:
            try:
                res = api_routes.sync_model_from_devices_db()
            except HTTPException as exc:
                raise ValueError(exc.detail) from exc
            return {"status": "synced", "station": (res.get("case") or {}).get("station_name"), "meta": res.get("meta")}

        return await _run_io(_sync)

    @server.tool(
        name="schedule_case_sync_to_modules",
        title="[高危写操作] 批量同步站区基线至三层计算模式",
        description="[高危写操作] 将 schedule.db 中的站区设备台账/油耗曲线或孤岛安全基线批量覆盖同步至周前、日前、日内计算模式。必须显式传入 confirm=true 才会执行。",
        annotations=HIGH_RISK_CONTROL_ANNOT,
        meta={"module": "schedule", "risk_level": "high_risk_control", "requires_confirm": True},
    )
    async def schedule_case_sync_to_modules(
        scope: SyncScopeLiteral = "all",
        modules: list[ModuleLiteral] | None = None,
        confirm: bool = False,
    ) -> dict[str, Any]:
        target_mods = list(modules) if modules else ["weekly", "daily", "intraday"]
        if not confirm:
            return _confirm_gate(
                "schedule_case_sync_to_modules",
                f"modules={target_mods}, scope={scope}",
                f"将把站区基准模型的 {scope} 参数批量覆盖写入 {target_mods} 下的全部计算模式。",
            )

        def _sync() -> dict[str, Any]:
            req = api_routes.CaseSyncToModulesRequest(scope=scope, modules=target_mods)
            try:
                return api_routes.sync_case_to_modules(req)
            except HTTPException as exc:
                raise ValueError(exc.detail) from exc

        return await _run_io(_sync)

    @server.tool(
        name="schedule_control_module",
        title="[高危控机操作] 按模块执行调度启停、发布、下发与回退",
        description="[高危控机操作] 对指定模块(weekly/daily/intraday)独立执行调度运行控制：pause(暂停自动)、resume(恢复自动)、publish(发布计划)、execute(下发执行并更新设备实时态)、rollback(回退发布版本)。涉及实际控机与运行状态切换，必须显式传入 confirm=true 才会执行。",
        annotations=HIGH_RISK_CONTROL_ANNOT,
        meta={"module": "schedule", "risk_level": "high_risk_control", "requires_confirm": True},
    )
    async def schedule_control_module(
        module: ModuleLiteral,
        action: ControlActionLiteral,
        mode_id: str | None = None,
        run_id: str | None = None,
        confirm: bool = False,
    ) -> dict[str, Any]:
        if not confirm:
            return _confirm_gate(
                "schedule_control_module",
                f"{module} -> {action} (mode_id={mode_id}, run_id={run_id})",
                f"将对 {module} 模块执行控制指令 `{action}`，直接影响该层级的自动滚动、已发布版本或实时下发状态。",
            )

        def _sync() -> dict[str, Any]:
            try:
                if action == "execute":
                    return api_routes.control("execute", plan_id=run_id)
                return api_routes.module_control_action(module, action, mode_id=mode_id)
            except HTTPException as exc:
                raise ValueError(exc.detail) from exc

        return await _run_io(_sync)

    # =========================================================================
    # D. 标准只读 MCP Resources（resources/list & resources/read）
    # =========================================================================

    @server.resource("schedule://overview", name="全站调度总览与三层评价", mime_type="application/json")
    async def res_overview() -> str:
        return json.dumps(await schedule_system_overview(), ensure_ascii=False, indent=2)

    @server.resource("schedule://station/model", name="站区电网设备台账与安全边界", mime_type="application/json")
    async def res_station_model() -> str:
        return json.dumps(await schedule_station_model_get(), ensure_ascii=False, indent=2)

    @server.resource("schedule://station/runtime", name="全站实时设备运行初态快照", mime_type="application/json")
    async def res_runtime_state() -> str:
        return json.dumps(await schedule_runtime_state_get(), ensure_ascii=False, indent=2)

    @server.resource("schedule://datasources/status", name="五大 RTDB/SQLite 数据库诊断状态", mime_type="application/json")
    async def res_datasources_status() -> str:
        return json.dumps(await schedule_datasources_status(), ensure_ascii=False, indent=2)

    @server.resource("schedule://modules/{module}/modes", name="指定调度模块的计算模式与跑分清单", mime_type="application/json")
    async def res_module_modes(module: str) -> str:
        return json.dumps(await _run_io(api_routes.list_module_modes, module), ensure_ascii=False, indent=2)

    # =========================================================================
    # E. 工程分析 MCP Prompts（prompts/list & prompts/get）
    # =========================================================================

    @server.prompt(
        name="schedule_daily_briefing",
        title="南极秦岭站每日调度运行简报",
        description="引导 AI 读取全站总览、三层评价对比与实时初态，生成面向现场值班工程师的调度简报。",
    )
    def prompt_daily_briefing() -> str:
        return (
            "请调用 `schedule_system_overview`、`schedule_runtime_state_get` 以及 "
            "`schedule_mode_compare(module='weekly')`、`schedule_mode_compare(module='daily')`，"
            "用简洁工程中文输出南极秦岭站今日调度简报，包含：\n"
            "1. 周前/日前/日内三层计划的绿电渗透率、新能源消纳率、柴油消耗(L)、零柴时段占比与安全校核结果；\n"
            "2. 当前储氢罐余量(kg)与储能 SOC(%) 裕度评估；\n"
            "3. 三层多模式对比中最优节油方案及相对基准节油率；\n"
            "4. 若存在任何安全告警(ALERT)、未收敛(NOT SOLVED)或数据库离线异常，给出优先排查建议。"
        )

    @server.prompt(
        name="schedule_extreme_weather_stress_test",
        title="极地暴雪/风电骤降压测对照工作流",
        description="在不影响生产方案的前提下，自动克隆隔离计算模式、注入风电骤降与负荷抬升并对比省油与安全边界。",
    )
    def prompt_extreme_weather_stress_test(
        module: str = "daily",
        wind_scale: float = 0.7,
        demand_scale: float = 1.15,
    ) -> str:
        return (
            f"请对 `{module}` 层级执行一次隔离极地暴雪压测：\n"
            f"1. 先调用 `schedule_mode_list(module='{module}')` 确认现有基线模式；\n"
            f"2. 调用 `schedule_mode_clone` 克隆一套隔离模式（如 `stress_blizzard`），绝不修改原生产模式；\n"
            f"3. 调用 `schedule_mode_update` 将新模式的 `wind_scale={wind_scale}`、`demand_scale={demand_scale}`；\n"
            f"4. 调用 `schedule_mode_run` 执行严格 MILP 求解；\n"
            f"5. 调用 `schedule_mode_compare(module='{module}')` 对比新压测方案与原正常方案的柴油增量、弃电量、柔性负荷响应及孤岛旋转备用安全状态，并给出应对建议。"
        )

    @server.prompt(
        name="schedule_diesel_reduction_diagnosis",
        title="降柴减碳与绿电消纳诊断分析",
        description="定位柴油消耗偏高或弃电原因，分析储能、氢能与柔性负荷调用潜力并给出调参建议。",
    )
    def prompt_diesel_reduction_diagnosis(module: str = "weekly") -> str:
        return (
            f"请调用 `schedule_station_model_get`、`schedule_mode_list(module='{module}')` 和 "
            f"`schedule_mode_compare(module='{module}')`，诊断 `{module}` 计划的柴油消耗与弃电成因：\n"
            "1. 检查储能日循环上限、SOC 区间、氢能最小开机时间/效率及柔性负荷开关是否限制了消纳；\n"
            "2. 如有必要，调用 `schedule_plan_dispatch_steps` 分页抽查柴发开机高峰时段，定位是缺风电、缺储氢还是旋转备用约束导致开机；\n"
            "3. 给出 2–3 条可落地的隔离模式调参建议（如需实际写入配置或控机，请先向用户列出变更计划并获确认）。"
        )

    return server


mcp = create_mcp_server()


class _ReentrantMCPStreamableHTTPApp:
    """可重入的 Streamable HTTP ASGI 端点：每次 FastAPI lifespan 启动重建独立 SessionManager。"""

    def __init__(self, fastmcp_server: FastMCP) -> None:
        self._fastmcp = fastmcp_server
        self._manager: StreamableHTTPSessionManager | None = None

    @asynccontextmanager
    async def lifespan(self):
        manager = StreamableHTTPSessionManager(
            app=self._fastmcp._mcp_server,
            event_store=None,
            json_response=True,
            stateless=True,
            security_settings=TransportSecuritySettings(enable_dns_rebinding_protection=False),
        )
        self._manager = manager
        try:
            async with manager.run():
                yield
        finally:
            self._manager = None

    async def __call__(self, scope, receive, send) -> None:
        if self._manager is None:
            raise RuntimeError("MCP Streamable HTTP 会话管理器尚未初始化，请确保 FastAPI lifespan 已运行")
        await self._manager.handle_request(scope, receive, send)


mcp_streamable_http_endpoint = _ReentrantMCPStreamableHTTPApp(mcp)
