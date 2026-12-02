from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from daily_plan.planner import DailyPlanner
from hourly_plan.planner import HourlyPlanner
from weekly_plan.planner import WeeklyPlanner

from .coordination import (
    compute_coordination_metrics,
    extract_daily_guidance,
    extract_intraday_coordination,
    initial_runtime_state,
    verify_plan_security,
)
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
    """确保指定模块在 schedule.db 中已初始化多计算模式。

    严格遵守零假数据原则：仅当 schedule.db 已存有真实电网模型时才基于该模型初始化模式，
    绝不回退内存 sample_data 伪造设备或预测曲线。
    """
    modes = store.list_module_modes(module.value)
    if not modes:
        stored_case = store.load_case()
        if stored_case is None:
            return []
        defaults = default_modes_for_module(module, base_case=stored_case)
        for m in defaults:
            store.save_module_mode(m)
        store.add_module_log(
            ModuleLogEntry(
                module=module,
                level="INFO",
                event="modes_initialized",
                message=f"已基于 schedule.db 真实电网模型为 {module.value} 模块初始化 {len(defaults)} 套独立计算模式",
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


def _is_valid_run(run: ModuleRunRecord | None) -> bool:
    """判定运行记录是否为有效可行解（避免超时空解或安全违规解向下游传导）。"""
    return bool(run is not None and run.status == "solved" and run.dispatch and run.security_report.passed)


def _latest_valid_module_run(store: ScheduleStore, module_name: str, mode_id: str | None) -> ModuleRunRecord | None:
    """优先查找指定模式下最近一次有效求解记录，若无则回退至同模块任意有效记录。"""
    if mode_id:
        for r in store.list_module_runs(module_name, mode_id=mode_id, limit=12):
            if _is_valid_run(r):
                return r
    for r in store.list_module_runs(module_name, mode_id=None, limit=20):
        if _is_valid_run(r):
            return r
    return None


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
    """按指定模块的独立计算模式执行 MILP 求解，实时输出全过程日志并落库结果与跨层衔接指标。"""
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

    run_prefix = "wk" if module == ModuleName.weekly else ("dy" if module == ModuleName.daily else "id")
    run_id = f"{run_prefix}-{mode_id}-{uuid.uuid4().hex[:8]}"

    def _log(level: str, event: str, message: str) -> None:
        store.add_module_log(
            ModuleLogEntry(
                module=module,
                mode_id=mode_id,
                run_id=run_id,
                level=level,  # type: ignore[arg-type]
                event=event,
                message=message,
                created_at=_now(),
            )
        )

    dem_max = max(mode.input_forecast.get("demand_kw", [0.0]) or [0.0])
    wind_max = max(mode.input_forecast.get("wind_kw", [0.0]) or [0.0])
    pv_max = max(mode.input_forecast.get("pv_kw", [0.0]) or [0.0])
    bat_cap = sum(b.capacity_kwh for b in case.batteries)
    h2_cap = sum(h.tank.capacity_kg for h in case.hydrogen_systems)
    _log(
        "INFO",
        "run_started",
        f"[1/6] 启动模式 [{mode.name}] | 柴发 {len(case.generators)}台 · 储能 {len(case.batteries)}组 ({bat_cap:.0f} kWh) · 氢储 {h2_cap:.0f} kg | 预测峰值 荷{dem_max:.1f}/风{wind_max:.1f}/光{pv_max:.1f} kW",
    )

    parent_run_id: str | None = None
    parent_module: str | None = None
    coord_metrics: dict[str, Any] = {}

    try:
        if module == ModuleName.weekly:
            guidance = CoordinationGuidance(
                hydrogen_level_weight=float(params.get("terminal_h2_weight", 72.0)),
            )
            _log(
                "INFO",
                "coordination_ready",
                f"[2/6] 周前顶层边界就绪 | 周末储氢目标 {float(params.get('terminal_h2_fraction', 0.42))*100:.0f}% · 周末 SOC 目标 {float(params.get('terminal_soc_fraction', 0.50))*100:.0f}%",
            )
            plan = WeeklyPlanner(case, solver_name=settings.name, solver_settings=settings).run(
                guidance=guidance,
                runtime_state=mode.runtime_state,
                forecast_override=mode.input_forecast,
                progress_callback=_log,
            )
            record = ModuleRunRecord(
                run_id=run_id,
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
            day_idx = int(params.get("day_index", 0))
            if params.get("use_weekly_guidance", True):
                parent_mode = params.get("parent_mode_id") or mode_id
                parent_run = _latest_valid_module_run(store, "weekly", parent_mode)
                if parent_run is not None:
                    parent_run_id = parent_run.run_id
                    parent_module = "weekly"
                    guidance, derived_state = extract_daily_guidance(
                        _plan_from_run(parent_run), case, day_index=day_idx
                    )
                    guidance = guidance.model_copy(
                        update={
                            "hydrogen_level_weight": float(params.get("guidance_h2_weight", 72.0)),
                            "battery_soc_weight": float(params.get("guidance_soc_weight", 5.0)),
                            "battery_trajectory_weight": float(params.get("guidance_soc_traj_weight", 1.2)),
                        }
                    )
                    _log(
                        "INFO",
                        "coordination_ready",
                        f"[2/6] 已衔接周前计划 {parent_run.run_id} (D{day_idx + 1}) | 承接96步储能SOC走廊、柴发基线与日末目标"
                        + (" · 已继承前一日末态初值" if derived_state is not None else " · 使用D1初始状态"),
                    )
                else:
                    _log("WARN", "coordination_ready", f"[2/6] 未检出有效的周前计划（已过滤未收敛/告警记录），日前 D{day_idx + 1} 将独立求解")
            else:
                _log("INFO", "coordination_ready", f"[2/6] 已关闭周前引导，日前 D{day_idx + 1} 独立求解")

            effective_state = derived_state if (day_idx > 0 and derived_state is not None) else mode.runtime_state
            plan = DailyPlanner(case, solver_name=settings.name, solver_settings=settings).run(
                guidance=guidance,
                runtime_state=effective_state,
                start_hour=float(day_idx * 24),
                window_start_step=day_idx * 96,
                forecast_override=mode.input_forecast,
                progress_callback=_log,
            )
            coord_metrics = compute_coordination_metrics(
                plan.dispatch, guidance, case, parent_run_id=parent_run_id, parent_module=parent_module
            )
            record = ModuleRunRecord(
                run_id=run_id,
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
                parent_run_id=parent_run_id,
                parent_module=parent_module,
                coordination_metrics=coord_metrics,
                algo_params_snapshot=params,
                created_at=_now(),
            )
        else:
            parent_plan = None
            if params.get("use_daily_guidance", True):
                parent_mode = params.get("parent_mode_id") or mode_id
                parent_run = _latest_valid_module_run(store, "daily", parent_mode)
                if parent_run is not None:
                    parent_run_id = parent_run.run_id
                    parent_module = "daily"
                    parent_plan = _plan_from_run(parent_run)

            planner = HourlyPlanner(case, solver_name=settings.name, solver_settings=settings)
            start_step = int(params.get("start_step", 0))
            if params.get("execution_mode") == "rolling_sim":
                roll_steps = int(params.get("rolling_steps", 8))
                _log(
                    "INFO",
                    "coordination_ready",
                    f"[2/6] 日内多步滚动闭环启动 (T{start_step} 起共 {roll_steps} 步)"
                    + (f" | 衔接日前计划 {parent_run_id}" if parent_run_id else " | 独立滚动模式"),
                )
                t0 = datetime.now(timezone.utc)
                sim = planner.run_rolling_simulation(
                    rolling_steps=roll_steps,
                    daily_plan=parent_plan,
                    start_step=start_step,
                    initial_state=mode.runtime_state if start_step == 0 else None,
                    wind_perturbation_pct=float(params.get("wind_perturbation_pct", 0.0)),
                    pv_perturbation_pct=float(params.get("pv_perturbation_pct", 0.0)),
                    demand_perturbation_pct=float(params.get("demand_perturbation_pct", 0.0)),
                    input_forecast=mode.input_forecast,
                    progress_callback=_log,
                )
                elapsed = round((datetime.now(timezone.utc) - t0).total_seconds(), 4)
                sec = verify_plan_security(case, sim.executed_trajectory, interval_minutes=sim.interval_minutes)
                if parent_plan is not None:
                    g_ref, _ = extract_intraday_coordination(
                        parent_plan, case, start_step=start_step, horizon_steps=len(sim.executed_trajectory) or 1
                    )
                    coord_metrics = compute_coordination_metrics(
                        sim.executed_trajectory, g_ref, case, parent_run_id=parent_run_id, parent_module=parent_module
                    )
                record = ModuleRunRecord(
                    run_id=run_id,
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
                    parent_run_id=parent_run_id,
                    parent_module=parent_module,
                    coordination_metrics=coord_metrics,
                    algo_params_snapshot=params,
                    created_at=_now(),
                )
            else:
                guidance = None
                derived_state = None
                if parent_plan is not None:
                    guidance, derived_state = extract_intraday_coordination(
                        parent_plan, case, start_step=start_step, horizon_steps=16
                    )
                    guidance = guidance.model_copy(
                        update={
                            "generator_deviation_weight": float(params.get("baseline_deviation_weight", 0.30)),
                            "battery_trajectory_weight": float(params.get("guidance_soc_traj_weight", 1.5)),
                        }
                    )
                    rem_min = min(guidance.battery_remaining_cycles.values()) if guidance.battery_remaining_cycles else 0.0
                    _log(
                        "INFO",
                        "coordination_ready",
                        f"[2/6] 已衔接日前计划 {parent_run_id} (起始步 T{start_step}) | 承接16步柴发与SOC轨迹 · 当日剩余动作配额 {rem_min:.2f} 次",
                    )
                else:
                    _log("WARN", "coordination_ready", f"[2/6] 未检出已运行的日前计划，日内 T{start_step} 窗口独立求解")

                w_p = float(params.get("wind_perturbation_pct", 0.0))
                pv_p = float(params.get("pv_perturbation_pct", 0.0))
                d_p = float(params.get("demand_perturbation_pct", 0.0))
                fc_override = {
                    "demand_kw": [round(max(0.0, v * (1.0 + d_p)), 3) for v in mode.input_forecast["demand_kw"]],
                    "wind_kw": [round(max(0.0, v * (1.0 + w_p)), 3) for v in mode.input_forecast["wind_kw"]],
                    "pv_kw": [round(max(0.0, v * (1.0 + pv_p)), 3) for v in mode.input_forecast["pv_kw"]],
                }
                effective_state = derived_state if (start_step > 0 and derived_state is not None) else mode.runtime_state
                plan = planner.run(
                    guidance=guidance,
                    runtime_state=effective_state,
                    start_hour=start_step * 0.25,
                    window_start_step=start_step,
                    forecast_override=fc_override,
                    progress_callback=_log,
                )
                coord_metrics = compute_coordination_metrics(
                    plan.dispatch, guidance, case, parent_run_id=parent_run_id, parent_module=parent_module
                )
                record = ModuleRunRecord(
                    run_id=run_id,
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
                    parent_run_id=parent_run_id,
                    parent_module=parent_module,
                    coordination_metrics=coord_metrics,
                    algo_params_snapshot=params,
                    created_at=_now(),
                )
    except Exception as exc:
        _log("ERROR", "run_failed", f"模式 [{mode.name}] 求解失败: {exc}")
        raise

    store.save_module_run(record)
    em = record.energy_metrics
    coord_tail = (
        f" | 衔接偏差 柴发MAE={coord_metrics.get('diesel_mae_kw', 0):.1f}kW · SOC末差={coord_metrics.get('terminal_soc_err_pct', 0):+.2f}%"
        if coord_metrics.get("linked")
        else ""
    )
    if record.status != "solved":
        _log(
            "ERROR",
            "run_completed",
            f"[6/6] 模式 [{mode.name}] 求解未收敛 ({record.elapsed_seconds:.2f}s) | 状态 {record.status} | 请适当放宽求解时限或检查设备约束",
        )
    else:
        _log(
            "INFO" if record.security_report.passed else "WARN",
            "run_completed",
            (
                f"[6/6] 模式 [{mode.name}] 落库完成 ({record.elapsed_seconds:.2f}s) | "
                f"负荷 {em.total_load_kwh:.1f} kWh · 新能源 {em.total_renewable_used_kwh:.1f} kWh · 柴发 {em.diesel_generation_kwh:.1f} kWh | "
                f"柴油 {record.fuel_summary.total_liters:.2f} L · 弃电 {em.total_renewable_curtailed_kwh:.1f} kWh · 运行成本 ¥{em.operating_cost_cny:.1f}{coord_tail}"
            ),
        )
    return record


def compare_module_modes(
    store: ScheduleStore,
    module: ModuleName,
    mode_ids: list[str] | None = None,
    baseline_mode_id: str | None = None,
) -> dict[str, Any]:
    """横向对比指定模块下多个计算模式的最新运行结果，输出全量电量/成本/柔性负荷/衔接评价与对齐曲线。"""
    modes = ensure_module_modes(store, module)
    target_ids = mode_ids if mode_ids else [m.mode_id for m in modes]

    records: list[ModuleRunRecord] = []
    for mid in target_ids:
        rec = store.latest_module_run(module.value, mid)
        if rec is not None:
            records.append(rec)

    if not records:
        return {
            "module": module.value,
            "baseline_mode_id": None,
            "items": [],
            "series": {},
            "evaluation_summary": {},
        }

    valid_records = [r for r in records if _is_valid_run(r)]
    pool = valid_records if valid_records else records

    base_rec = next((r for r in pool if r.mode_id == baseline_mode_id), None)
    if base_rec is None and baseline_mode_id:
        base_rec = next((r for r in records if r.mode_id == baseline_mode_id), None)
    if base_rec is None:
        base_rec = next((r for r in pool if r.mode_id == "diesel_baseline"), pool[-1])

    items: list[dict[str, Any]] = []
    series: dict[str, dict[str, list[float]]] = {}
    for rec in records:
        m = rec.energy_metrics
        valid = _is_valid_run(rec)
        base_valid = _is_valid_run(base_rec)
        if valid and base_valid:
            delta_diesel = round(rec.fuel_summary.total_liters - base_rec.fuel_summary.total_liters, 2)
            saving_pct = (
                round(-100.0 * delta_diesel / base_rec.fuel_summary.total_liters, 2)
                if base_rec.fuel_summary.total_liters > 1e-6
                else 0.0
            )
            delta_cost = round(m.operating_cost_cny - base_rec.energy_metrics.operating_cost_cny, 2)
            delta_curt = round(m.total_renewable_curtailed_kwh - base_rec.energy_metrics.total_renewable_curtailed_kwh, 2)
        else:
            delta_diesel = 0.0
            saving_pct = 0.0
            delta_cost = 0.0
            delta_curt = 0.0

        total_load_kwh = m.total_load_kwh if m.total_load_kwh > 0 else round(m.total_demand_kwh + m.total_flexible_load_kwh, 2)
        cm = rec.coordination_metrics or {}
        dt_h = rec.interval_minutes / 60.0 if rec.interval_minutes > 0 else 1.0
        wind_kw, pv_kw, ren_kw, dg_kw, bat_kw, load_kw, soc_pct = [], [], [], [], [], [], []
        ely_kw, h2_prod_r, fc_kw, h2_cons_r, h2_kg = [], [], [], [], []
        flex_kw, curt_kw = [], []
        for r in rec.dispatch:
            w = float((r.get("renewables") or {}).get("wind", 0.0))
            p = float((r.get("renewables") or {}).get("pv", 0.0))
            fl_v = sum(float(v) for v in (r.get("flexible_loads") or {}).values())
            ct_v = sum(float(v) for v in (r.get("renewable_curtailment") or {}).values())
            wind_kw.append(round(w, 2))
            pv_kw.append(round(p, 2))
            ren_kw.append(round(w + p, 2))
            dg_kw.append(round(sum(float(g.get("power_kw", 0.0)) for g in (r.get("generators") or {}).values()), 2))
            bats = list((r.get("batteries") or {}).values())
            bat_kw.append(round(sum(float(b.get("discharge_kw", 0.0)) - float(b.get("charge_kw", 0.0)) for b in bats), 2))
            load_kw.append(round(float(r.get("demand_kw", 0.0)) + fl_v, 2))
            flex_kw.append(round(fl_v, 2))
            curt_kw.append(round(ct_v, 2))
            if "battery_soc_weighted_pct" in r:
                soc_pct.append(round(float(r["battery_soc_weighted_pct"]), 2))
            else:
                soc_pct.append(round(sum(float(b.get("soc_pct", 0.0)) for b in bats) / len(bats), 2) if bats else 0.0)
            h2s = list((r.get("hydrogen") or {}).values())
            ely_kw.append(round(sum(float(h.get("electrolyzer_kw", 0.0)) for h in h2s), 2))
            fc_kw.append(round(sum(float(h.get("fuel_cell_kw", 0.0)) for h in h2s), 2))
            h2_prod_r.append(round(sum(float(h.get("h2_prod_rate_kg_h", float(h.get("h2_produced_kg", 0.0)) / dt_h)) for h in h2s), 3))
            h2_cons_r.append(round(sum(float(h.get("h2_cons_rate_kg_h", float(h.get("h2_consumed_kg", 0.0)) / dt_h)) for h in h2s), 3))
            h2_kg.append(round(float(h2s[0].get("level_kg", 0.0)), 2) if h2s else 0.0)

        items.append(
            {
                "mode_id": rec.mode_id,
                "mode_name": rec.mode_name,
                "run_id": rec.run_id,
                "parent_run_id": rec.parent_run_id,
                "status": rec.status,
                "valid_for_compare": valid,
                "solver": rec.solver,
                "elapsed_seconds": rec.elapsed_seconds,
                "objective": rec.objective,
                "total_load_kwh": total_load_kwh,
                "flexible_load_kwh": m.total_flexible_load_kwh,
                "flexible_load_min_kw": round(min(flex_kw), 2) if flex_kw else 0.0,
                "flexible_load_max_kw": round(max(flex_kw), 2) if flex_kw else 0.0,
                "renewable_used_kwh": m.total_renewable_used_kwh,
                "diesel_generation_kwh": m.diesel_generation_kwh,
                "diesel_liters": round(rec.fuel_summary.total_liters, 2),
                "delta_diesel_liters": delta_diesel,
                "diesel_saving_vs_baseline_pct": saving_pct,
                "delta_operating_cost_cny": delta_cost,
                "delta_curtailment_kwh": delta_curt,
                "renewable_penetration_pct": m.renewable_penetration_pct,
                "renewable_utilization_pct": m.renewable_utilization_pct,
                "curtailment_kwh": m.total_renewable_curtailed_kwh,
                "operating_cost_cny": m.operating_cost_cny,
                "fuel_cost_cny": m.fuel_cost_cny,
                "carbon_emission_kg": m.carbon_emission_kg,
                "carbon_reduced_kg": m.carbon_reduced_kg,
                "hydrogen_produced_kg": m.hydrogen_produced_kg,
                "hydrogen_consumed_kg": m.hydrogen_consumed_kg,
                "fuel_cell_kwh": m.fuel_cell_generation_kwh,
                "zero_diesel_ratio_pct": m.zero_diesel_ratio_pct,
                "lost_load_kwh": m.lost_load_kwh,
                "security_passed": rec.security_report.passed,
                "security_violations": rec.security_report.violations[:4],
                "coordination_linked": bool(cm.get("linked")),
                "coordination_parent": cm.get("parent_module"),
                "coordination_diesel_mae_kw": cm.get("diesel_mae_kw", 0.0),
                "coordination_soc_err_pct": cm.get("terminal_soc_err_pct", 0.0),
                "coordination_h2_err_kg": cm.get("terminal_h2_err_kg", 0.0),
                "created_at": rec.created_at,
            }
        )

        series[rec.mode_id] = {
            "wind_kw": wind_kw,
            "pv_kw": pv_kw,
            "renewable_kw": ren_kw,
            "diesel_kw": dg_kw,
            "battery_net_kw": bat_kw,
            "load_kw": load_kw,
            "flexible_load_kw": flex_kw,
            "curtailment_kw": curt_kw,
            "soc_pct": soc_pct,
            "electrolyzer_kw": ely_kw,
            "h2_prod_kg_h": h2_prod_r,
            "fuel_cell_kw": fc_kw,
            "h2_cons_kg_h": h2_cons_r,
            "h2_kg": h2_kg,
            "cumulative_liters": rec.fuel_summary.cumulative_liters,
        }

    valid_items = [it for it in items if it["valid_for_compare"]]
    eval_summary: dict[str, Any] = {
        "total_count": len(items),
        "valid_count": len(valid_items),
        "baseline_mode_id": base_rec.mode_id,
        "baseline_mode_name": base_rec.mode_name,
    }
    if valid_items:
        best_diesel = min(valid_items, key=lambda x: (x["diesel_liters"], x["operating_cost_cny"]))
        best_ren = max(valid_items, key=lambda x: (x["renewable_utilization_pct"], x["renewable_penetration_pct"]))
        best_cost = min(valid_items, key=lambda x: x["operating_cost_cny"])
        eval_summary.update(
            {
                "best_diesel_mode_id": best_diesel["mode_id"],
                "best_diesel_mode_name": best_diesel["mode_name"],
                "best_diesel_liters": best_diesel["diesel_liters"],
                "max_diesel_saving_liters": round(max(0.0, -best_diesel["delta_diesel_liters"]), 2),
                "max_diesel_saving_pct": round(max(0.0, best_diesel["diesel_saving_vs_baseline_pct"]), 2),
                "best_renewable_mode_id": best_ren["mode_id"],
                "best_renewable_mode_name": best_ren["mode_name"],
                "best_renewable_util_pct": best_ren["renewable_utilization_pct"],
                "best_renewable_pen_pct": best_ren["renewable_penetration_pct"],
                "lowest_cost_mode_id": best_cost["mode_id"],
                "lowest_cost_mode_name": best_cost["mode_name"],
                "lowest_cost_cny": best_cost["operating_cost_cny"],
            }
        )

    return {
        "module": module.value,
        "baseline_mode_id": base_rec.mode_id,
        "items": items,
        "series": series,
        "evaluation_summary": eval_summary,
    }
