from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from daily_plan.planner import DailyPlanner
from hourly_plan.planner import HourlyPlanner
from weekly_plan.planner import WeeklyPlanner

from .coordination import extract_daily_guidance, extract_intraday_guidance, initial_runtime_state, verify_plan_security
from .sample_data import default_case
from .schemas import (
    CaseData,
    CoordinationGuidance,
    DailyAlgoParams,
    Horizon,
    IntradayAlgoParams,
    ModuleLogEntry,
    ModuleModeConfig,
    ModuleName,
    ModuleRunRecord,
    PlanResult,
    WeeklyAlgoParams,
    SolverSettings,
)
from .store import ScheduleStore


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def module_horizon(module: ModuleName) -> Horizon:
    if module == ModuleName.weekly:
        return Horizon.weekly()
    if module == ModuleName.daily:
        return Horizon.daily()
    return Horizon.hourly()


def validate_algo_params(module: ModuleName, raw: dict[str, Any]) -> dict[str, Any]:
    """按所属模块强校验专属算法参数，确保三模块参数体系相互独立。"""
    if module == ModuleName.weekly:
        return WeeklyAlgoParams.model_validate(raw or {}).model_dump(mode="json")
    if module == ModuleName.daily:
        return DailyAlgoParams.model_validate(raw or {}).model_dump(mode="json")
    return IntradayAlgoParams.model_validate(raw or {}).model_dump(mode="json")


def default_modes_for_module(module: ModuleName, base_case: CaseData | None = None) -> list[ModuleModeConfig]:
    """为指定模块生成 3 套完全隔离的典型南极秦岭站计算模式。"""
    base = base_case or default_case()
    horizon = module_horizon(module)
    ts = _now()

    def _mk_forecast(case_obj: CaseData, start_h: float = 0.0) -> dict[str, list[float]]:
        fc = case_obj.forecast_for(horizon, start_hour=start_h)
        return {k: [round(float(v), 2) for v in vals] for k, vals in fc.items()}

    # 模式 1：新能源+氢储优先（默认最优减柴策略）
    case_green = base.model_copy(deep=True)
    # 模式 2：极寒高安全保守模式（提高旋转备用与构网支撑裕度，应对南极极端强风突变）
    case_safe = base.model_copy(deep=True)
    case_safe.security = case_safe.security.model_copy(
        update={
            "load_reserve_fraction": 0.15,
            "wind_reserve_fraction": 0.22,
            "pv_reserve_fraction": 0.15,
            "min_grid_forming_ratio": 0.55,
            "renewable_curtailment_penalty": 0.45,
        }
    )
    # 模式 3：常规无氢储对照基线（仅保留电化学储能/或常规柴发主导，用于量化氢储协同真实节油收益）
    case_diesel = base.model_copy(deep=True)
    case_diesel.hydrogen_systems = []

    if module == ModuleName.weekly:
        return [
            ModuleModeConfig(
                module=module,
                mode_id="green_h2_priority",
                name="新能源+氢储优先",
                description="完整协同风/光/PEM制氢/储氢/燃料电池/储能与柔性负荷，最大化跨周绿电消纳并极小化柴油消耗",
                case_data=case_green,
                input_forecast=_mk_forecast(case_green),
                runtime_state=initial_runtime_state(case_green),
                algo_params=WeeklyAlgoParams(
                    enable_hydrogen=True,
                    enable_battery=True,
                    enable_flexible_loads=True,
                    terminal_h2_fraction=0.42,
                    terminal_h2_weight=72.0,
                    curtailment_penalty=0.75,
                ).model_dump(mode="json"),
                updated_at=ts,
            ),
            ModuleModeConfig(
                module=module,
                mode_id="security_conservative",
                name="极寒高安全保守",
                description="提高风光荷旋转备用与构网支撑容量占比，保留更高周末储氢与SOC应急余量",
                case_data=case_safe,
                input_forecast=_mk_forecast(case_safe),
                runtime_state=initial_runtime_state(case_safe),
                algo_params=WeeklyAlgoParams(
                    enable_hydrogen=True,
                    enable_battery=True,
                    enable_flexible_loads=True,
                    terminal_h2_fraction=0.55,
                    terminal_soc_fraction=0.60,
                    terminal_h2_weight=95.0,
                    curtailment_penalty=0.45,
                ).model_dump(mode="json"),
                updated_at=ts,
            ),
            ModuleModeConfig(
                module=module,
                mode_id="diesel_baseline",
                name="无氢能对照基线",
                description="关闭氢能长时储能系统作为工程对照组，用于量化绿氢跨日蓄能带来的节油与降弃电收益",
                case_data=case_diesel,
                input_forecast=_mk_forecast(case_diesel),
                runtime_state=initial_runtime_state(case_diesel),
                algo_params=WeeklyAlgoParams(
                    enable_hydrogen=False,
                    enable_battery=True,
                    enable_flexible_loads=True,
                    curtailment_penalty=0.70,
                ).model_dump(mode="json"),
                updated_at=ts,
            ),
        ]

    if module == ModuleName.daily:
        return [
            ModuleModeConfig(
                module=module,
                mode_id="green_h2_priority",
                name="新能源+氢储优先",
                description="96×15min 精细化日前调度，承接周前储氢引导，充分调动储能、制氢与柔性负荷消纳绿电",
                case_data=case_green,
                input_forecast=_mk_forecast(case_green, start_h=0.0),
                runtime_state=initial_runtime_state(case_green),
                algo_params=DailyAlgoParams(
                    day_index=0,
                    use_weekly_guidance=True,
                    parent_mode_id="green_h2_priority",
                    enable_hydrogen=True,
                    enable_battery=True,
                    enable_flexible_loads=True,
                    load_reserve_fraction=0.10,
                    wind_reserve_fraction=0.14,
                    pv_reserve_fraction=0.10,
                    min_grid_forming_ratio=0.35,
                    curtailment_penalty=0.75,
                ).model_dump(mode="json"),
                updated_at=ts,
            ),
            ModuleModeConfig(
                module=module,
                mode_id="security_conservative",
                name="极寒暴雪保供模式",
                description="聚焦第5天暴雪低风窗口（D5）并提升动态旋转备用与构网在线占比，验证极端天气保电与减柴平衡",
                case_data=case_safe,
                input_forecast=_mk_forecast(case_safe, start_h=96.0),
                runtime_state=initial_runtime_state(case_safe),
                algo_params=DailyAlgoParams(
                    day_index=4,
                    use_weekly_guidance=True,
                    parent_mode_id="security_conservative",
                    enable_hydrogen=True,
                    enable_battery=True,
                    enable_flexible_loads=True,
                    load_reserve_fraction=0.15,
                    wind_reserve_fraction=0.22,
                    pv_reserve_fraction=0.15,
                    min_grid_forming_ratio=0.55,
                    curtailment_penalty=0.50,
                ).model_dump(mode="json"),
                updated_at=ts,
            ),
            ModuleModeConfig(
                module=module,
                mode_id="diesel_baseline",
                name="无氢能对照基线",
                description="关闭氢能系统与柔性负荷偏移作为日前对照组，量化多能协同减柴收益",
                case_data=case_diesel,
                input_forecast=_mk_forecast(case_diesel, start_h=0.0),
                runtime_state=initial_runtime_state(case_diesel),
                algo_params=DailyAlgoParams(
                    day_index=0,
                    use_weekly_guidance=False,
                    enable_hydrogen=False,
                    enable_battery=True,
                    enable_flexible_loads=False,
                    curtailment_penalty=0.70,
                ).model_dump(mode="json"),
                updated_at=ts,
            ),
        ]

    # 日内滚动模块（16×15min）
    return [
        ModuleModeConfig(
            module=module,
            mode_id="green_h2_priority",
            name="常规跟踪滚动",
            description="基于超短期预测滚动优化未来4小时（16×15m），仅执行首步15分钟并优先由氢储平抑微小偏差",
            case_data=case_green,
            input_forecast=_mk_forecast(case_green, start_h=0.0),
            runtime_state=initial_runtime_state(case_green),
            algo_params=IntradayAlgoParams(
                start_step=0,
                execution_mode="single",
                rolling_steps=8,
                use_daily_guidance=True,
                parent_mode_id="green_h2_priority",
                enable_hydrogen=True,
                enable_battery=True,
                enable_flexible_loads=True,
                baseline_deviation_weight=0.30,
                wind_perturbation_pct=0.0,
            ).model_dump(mode="json"),
            updated_at=ts,
        ),
        ModuleModeConfig(
            module=module,
            mode_id="wind_drop_closed_loop",
            name="风电骤降闭环仿真",
            description="注入-20%超短期风电突降扰动，执行8步连续闭环滚动仿真，检验储能/氢燃料电池快速兜底能力",
            case_data=case_safe,
            input_forecast=_mk_forecast(case_safe, start_h=0.0),
            runtime_state=initial_runtime_state(case_safe),
            algo_params=IntradayAlgoParams(
                start_step=0,
                execution_mode="rolling_sim",
                rolling_steps=8,
                use_daily_guidance=True,
                parent_mode_id="green_h2_priority",
                enable_hydrogen=True,
                enable_battery=True,
                enable_flexible_loads=True,
                baseline_deviation_weight=0.45,
                wind_perturbation_pct=-0.20,
            ).model_dump(mode="json"),
            updated_at=ts,
        ),
        ModuleModeConfig(
            module=module,
            mode_id="diesel_baseline",
            name="无氢储应急滚动对照",
            description="关闭氢能系统并在-20%风电扰动下滚动运行，对比验证氢储对减少日内柴发频繁启停的作用",
            case_data=case_diesel,
            input_forecast=_mk_forecast(case_diesel, start_h=0.0),
            runtime_state=initial_runtime_state(case_diesel),
            algo_params=IntradayAlgoParams(
                start_step=0,
                execution_mode="rolling_sim",
                rolling_steps=8,
                use_daily_guidance=False,
                enable_hydrogen=False,
                enable_battery=True,
                enable_flexible_loads=False,
                baseline_deviation_weight=0.20,
                wind_perturbation_pct=-0.20,
            ).model_dump(mode="json"),
            updated_at=ts,
        ),
    ]


def ensure_module_modes(store: ScheduleStore, module: ModuleName) -> list[ModuleModeConfig]:
    """确保指定模块在 schedule.db 中已初始化多计算模式（优先基于 schedule.db 真实电网模型）。"""
    modes = store.list_module_modes(module.value)
    if not modes:
        stored_case = store.load_case()
        defaults = default_modes_for_module(module, base_case=stored_case)
        for m in defaults:
            store.save_module_mode(m)
        store.add_module_log(
            ModuleLogEntry(
                module=module,
                level="INFO",
                event="modes_initialized",
                message=f"已为 {module.value} 模块初始化 {len(defaults)} 套独立计算模式（来源={'schedule.db' if stored_case else 'default'}）",
                created_at=_now(),
            )
        )
        return defaults
    return modes


def _prepare_effective_case(mode: ModuleModeConfig, params: dict[str, Any]) -> CaseData:
    """根据当前计算模式独享的模型开关与参数组装隔离后的 CaseData，绝不修改其他模式。"""
    case = mode.case_data.model_copy(deep=True)
    if not params.get("enable_hydrogen", True):
        case.hydrogen_systems = []
    if not params.get("enable_battery", True):
        case.batteries = []
    if not params.get("enable_flexible_loads", True):
        case.flexible_loads = []

    sec_patch: dict[str, Any] = {}
    if "curtailment_penalty" in params:
        sec_patch["renewable_curtailment_penalty"] = float(params["curtailment_penalty"])
    for key in ("load_reserve_fraction", "wind_reserve_fraction", "pv_reserve_fraction", "min_grid_forming_ratio"):
        if key in params:
            sec_patch[key] = float(params[key])
    if sec_patch:
        case.security = case.security.model_copy(update=sec_patch)

    if mode.module == ModuleName.weekly:
        if "terminal_h2_fraction" in params:
            for hs in case.hydrogen_systems:
                hs.tank.terminal_level_fraction = float(params["terminal_h2_fraction"])
        if "terminal_soc_fraction" in params:
            for bat in case.batteries:
                bat.terminal_soc = float(params["terminal_soc_fraction"])

    return case


def _plan_from_run(run: ModuleRunRecord) -> PlanResult:
    from .schemas import HorizonName, SolveReport

    kind = HorizonName.hourly if run.module == ModuleName.intraday else HorizonName(run.module.value)
    return PlanResult(
        plan_id=run.run_id,
        kind=kind,
        horizon_steps=run.horizon_steps,
        interval_minutes=run.interval_minutes,
        status=run.status,
        dispatch=run.dispatch,
        executed_dispatch=run.executed_dispatch,
        fuel_summary=run.fuel_summary,
        energy_metrics=run.energy_metrics,
        security_report=run.security_report,
        terminal_state=run.terminal_state,
        solver_report=SolveReport(
            solver=run.solver,
            status="ok",
            termination="optimal",
            objective=run.objective,
            mip_gap=run.mip_gap,
            elapsed_seconds=run.elapsed_seconds,
        ),
        created_at=run.created_at,
    )


def execute_module_mode(store: ScheduleStore, module: ModuleName, mode_id: str) -> ModuleRunRecord:
    """按指定模块的独立计算模式执行 MILP 求解，落库运行结果与详细运行日志。"""
    ensure_module_modes(store, module)
    mode = store.get_module_mode(module.value, mode_id)
    if mode is None:
        raise ValueError(f"未找到计算模式 {module.value}/{mode_id}")

    params = validate_algo_params(module, mode.algo_params)
    case = _prepare_effective_case(mode, params)
    settings = SolverSettings(
        name=params["solver"],
        time_limit_seconds=float(params["time_limit_seconds"]),
        mip_gap=float(params["mip_gap"]),
    )

    store.add_module_log(
        ModuleLogEntry(
            module=module,
            mode_id=mode_id,
            level="INFO",
            event="run_started",
            message=f"启动模式 [{mode.name}] 求解 | 求解器={settings.name} | Gap={settings.mip_gap} | H2={params.get('enable_hydrogen')} | BESS={params.get('enable_battery')}",
            created_at=_now(),
        )
    )

    try:
        if module == ModuleName.weekly:
            guidance = CoordinationGuidance(
                hydrogen_level_weight=float(params.get("terminal_h2_weight", 72.0)),
            )
            plan = WeeklyPlanner(case, solver_name=settings.name, solver_settings=settings).run(
                guidance=guidance,
                runtime_state=mode.runtime_state,
                forecast_override=mode.input_forecast,
            )
            record = ModuleRunRecord(
                run_id=f"wk-{mode_id}-{uuid.uuid4().hex[:8]}",
                module=module,
                mode_id=mode_id,
                mode_name=mode.name,
                status=plan.status,
                solver=plan.solver_report.solver,
                objective=plan.solver_report.objective,
                mip_gap=plan.solver_report.mip_gap,
                elapsed_seconds=plan.solver_report.elapsed_seconds,
                horizon_steps=plan.horizon_steps,
                interval_minutes=plan.interval_minutes,
                dispatch=plan.dispatch,
                executed_dispatch=plan.executed_dispatch,
                fuel_summary=plan.fuel_summary,
                energy_metrics=plan.energy_metrics,
                security_report=plan.security_report,
                terminal_state=plan.terminal_state,
                algo_params_snapshot=params,
                created_at=_now(),
            )
        elif module == ModuleName.daily:
            guidance = None
            derived_state = None
            if params.get("use_weekly_guidance", True):
                parent_mode = params.get("parent_mode_id") or mode_id
                parent_run = store.latest_module_run("weekly", parent_mode) or store.latest_module_run("weekly", None)
                if parent_run is not None:
                    guidance, derived_state = extract_daily_guidance(
                        _plan_from_run(parent_run), case, day_index=int(params.get("day_index", 0))
                    )
                    guidance = guidance.model_copy(
                        update={
                            "hydrogen_level_weight": float(params.get("guidance_h2_weight", 72.0)),
                            "battery_soc_weight": float(params.get("guidance_soc_weight", 5.0)),
                        }
                    )
            plan = DailyPlanner(case, solver_name=settings.name, solver_settings=settings).run(
                guidance=guidance,
                runtime_state=mode.runtime_state or derived_state,
                start_hour=float(int(params.get("day_index", 0)) * 24),
                window_start_step=int(params.get("day_index", 0)) * 96,
                forecast_override=mode.input_forecast,
            )
            record = ModuleRunRecord(
                run_id=f"dy-{mode_id}-{uuid.uuid4().hex[:8]}",
                module=module,
                mode_id=mode_id,
                mode_name=mode.name,
                status=plan.status,
                solver=plan.solver_report.solver,
                objective=plan.solver_report.objective,
                mip_gap=plan.solver_report.mip_gap,
                elapsed_seconds=plan.solver_report.elapsed_seconds,
                horizon_steps=plan.horizon_steps,
                interval_minutes=plan.interval_minutes,
                dispatch=plan.dispatch,
                executed_dispatch=plan.executed_dispatch,
                fuel_summary=plan.fuel_summary,
                energy_metrics=plan.energy_metrics,
                security_report=plan.security_report,
                terminal_state=plan.terminal_state,
                algo_params_snapshot=params,
                created_at=_now(),
            )
        else:
            parent_plan = None
            if params.get("use_daily_guidance", True):
                parent_mode = params.get("parent_mode_id") or mode_id
                parent_run = store.latest_module_run("daily", parent_mode) or store.latest_module_run("daily", None)
                if parent_run is not None:
                    parent_plan = _plan_from_run(parent_run)

            planner = HourlyPlanner(case, solver_name=settings.name, solver_settings=settings)
            start_step = int(params.get("start_step", 0))
            if params.get("execution_mode") == "rolling_sim":
                t0 = datetime.now(timezone.utc)
                sim = planner.run_rolling_simulation(
                    rolling_steps=int(params.get("rolling_steps", 8)),
                    daily_plan=parent_plan,
                    start_step=start_step,
                    initial_state=mode.runtime_state,
                    wind_perturbation_pct=float(params.get("wind_perturbation_pct", 0.0)),
                    pv_perturbation_pct=float(params.get("pv_perturbation_pct", 0.0)),
                    demand_perturbation_pct=float(params.get("demand_perturbation_pct", 0.0)),
                )
                elapsed = round((datetime.now(timezone.utc) - t0).total_seconds(), 4)
                sec = verify_plan_security(case, sim.executed_trajectory)
                record = ModuleRunRecord(
                    run_id=f"id-{mode_id}-{uuid.uuid4().hex[:8]}",
                    module=module,
                    mode_id=mode_id,
                    mode_name=mode.name,
                    status="solved" if sim.executed_trajectory else "not_solved",
                    solver=settings.name,
                    objective=None,
                    mip_gap=settings.mip_gap,
                    elapsed_seconds=elapsed,
                    horizon_steps=sim.rolling_steps,
                    interval_minutes=sim.interval_minutes,
                    dispatch=sim.executed_trajectory,
                    executed_dispatch=sim.executed_trajectory,
                    fuel_summary=sim.fuel_summary,
                    energy_metrics=sim.energy_metrics,
                    security_report=sec,
                    terminal_state=sim.final_state,
                    algo_params_snapshot=params,
                    created_at=_now(),
                )
            else:
                guidance = None
                if parent_plan is not None:
                    guidance = extract_intraday_guidance(parent_plan, case, start_step=start_step, horizon_steps=16).model_copy(
                        update={"generator_deviation_weight": float(params.get("baseline_deviation_weight", 0.30))}
                    )
                # 将模式独享超短期预测结合扰动百分比构造实际求解输入
                w_p = float(params.get("wind_perturbation_pct", 0.0))
                pv_p = float(params.get("pv_perturbation_pct", 0.0))
                d_p = float(params.get("demand_perturbation_pct", 0.0))
                fc_override = {
                    "demand_kw": [round(max(0.0, v * (1.0 + d_p)), 3) for v in mode.input_forecast["demand_kw"]],
                    "wind_kw": [round(max(0.0, v * (1.0 + w_p)), 3) for v in mode.input_forecast["wind_kw"]],
                    "pv_kw": [round(max(0.0, v * (1.0 + pv_p)), 3) for v in mode.input_forecast["pv_kw"]],
                }
                plan = planner.run(
                    guidance=guidance,
                    runtime_state=mode.runtime_state,
                    start_hour=start_step * 0.25,
                    window_start_step=start_step,
                    forecast_override=fc_override,
                )
                record = ModuleRunRecord(
                    run_id=f"id-{mode_id}-{uuid.uuid4().hex[:8]}",
                    module=module,
                    mode_id=mode_id,
                    mode_name=mode.name,
                    status=plan.status,
                    solver=plan.solver_report.solver,
                    objective=plan.solver_report.objective,
                    mip_gap=plan.solver_report.mip_gap,
                    elapsed_seconds=plan.solver_report.elapsed_seconds,
                    horizon_steps=plan.horizon_steps,
                    interval_minutes=plan.interval_minutes,
                    dispatch=plan.dispatch,
                    executed_dispatch=plan.executed_dispatch,
                    fuel_summary=plan.fuel_summary,
                    energy_metrics=plan.energy_metrics,
                    security_report=plan.security_report,
                    terminal_state=plan.terminal_state,
                    algo_params_snapshot=params,
                    created_at=_now(),
                )
    except Exception as exc:
        store.add_module_log(
            ModuleLogEntry(
                module=module,
                mode_id=mode_id,
                level="ERROR",
                event="run_failed",
                message=f"模式 [{mode.name}] 求解失败: {exc}",
                created_at=_now(),
            )
        )
        raise

    store.save_module_run(record)
    store.add_module_log(
        ModuleLogEntry(
            module=module,
            mode_id=mode_id,
            run_id=record.run_id,
            level="INFO" if record.security_report.passed else "WARN",
            event="run_completed",
            message=(
                f"模式 [{mode.name}] 完成 ({record.elapsed_seconds:.2f}s) | "
                f"柴油 {record.fuel_summary.total_liters:.2f} L | 渗透 {record.energy_metrics.renewable_penetration_pct:.1f}% | "
                f"消纳 {record.energy_metrics.renewable_utilization_pct:.1f}% | 安全={'PASS' if record.security_report.passed else 'ALERT'}"
            ),
            created_at=_now(),
        )
    )
    return record


def compare_module_modes(
    store: ScheduleStore,
    module: ModuleName,
    mode_ids: list[str] | None = None,
    baseline_mode_id: str | None = None,
) -> dict[str, Any]:
    """横向对比指定模块下多个计算模式的最新运行结果，输出指标差值与对齐曲线序列。"""
    modes = ensure_module_modes(store, module)
    target_ids = mode_ids if mode_ids else [m.mode_id for m in modes]

    records: list[ModuleRunRecord] = []
    for mid in target_ids:
        rec = store.latest_module_run(module.value, mid)
        if rec is not None:
            records.append(rec)

    if not records:
        return {"module": module.value, "baseline_mode_id": None, "items": [], "series": {}}

    base_rec = next((r for r in records if r.mode_id == baseline_mode_id), None)
    if base_rec is None:
        base_rec = next((r for r in records if r.mode_id == "diesel_baseline"), records[-1])

    items: list[dict[str, Any]] = []
    series: dict[str, dict[str, list[float]]] = {}
    for rec in records:
        m = rec.energy_metrics
        delta_diesel = round(rec.fuel_summary.total_liters - base_rec.fuel_summary.total_liters, 2)
        saving_pct = (
            round(-100.0 * delta_diesel / base_rec.fuel_summary.total_liters, 2)
            if base_rec.fuel_summary.total_liters > 1e-6
            else 0.0
        )
        items.append(
            {
                "mode_id": rec.mode_id,
                "mode_name": rec.mode_name,
                "run_id": rec.run_id,
                "status": rec.status,
                "solver": rec.solver,
                "elapsed_seconds": rec.elapsed_seconds,
                "objective": rec.objective,
                "diesel_liters": round(rec.fuel_summary.total_liters, 2),
                "delta_diesel_liters": delta_diesel,
                "diesel_saving_vs_baseline_pct": saving_pct,
                "renewable_penetration_pct": m.renewable_penetration_pct,
                "renewable_utilization_pct": m.renewable_utilization_pct,
                "curtailment_kwh": m.total_renewable_curtailed_kwh,
                "hydrogen_produced_kg": m.hydrogen_produced_kg,
                "fuel_cell_kwh": m.fuel_cell_generation_kwh,
                "zero_diesel_ratio_pct": m.zero_diesel_ratio_pct,
                "lost_load_kwh": m.lost_load_kwh,
                "security_passed": rec.security_report.passed,
                "created_at": rec.created_at,
            }
        )
        # 提取供前端叠加对比的核心曲线序列
        dg_kw = [round(sum(float(g.get("power_kw", 0.0)) for g in r.get("generators", {}).values()), 2) for r in rec.dispatch]
        soc_pct = [round(next(iter(r.get("batteries", {}).values()), {}).get("soc_pct", 0.0), 2) for r in rec.dispatch]
        h2_kg = [round(next(iter(r.get("hydrogen", {}).values()), {}).get("level_kg", 0.0), 2) for r in rec.dispatch]
        series[rec.mode_id] = {
            "diesel_kw": dg_kw,
            "cumulative_liters": rec.fuel_summary.cumulative_liters,
            "soc_pct": soc_pct,
            "h2_kg": h2_kg,
        }

    return {
        "module": module.value,
        "baseline_mode_id": base_rec.mode_id,
        "items": items,
        "series": series,
    }
