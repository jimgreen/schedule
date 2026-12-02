from __future__ import annotations

from typing import Any

import numpy as np

from .schemas import (
    CaseData,
    CoordinationGuidance,
    Horizon,
    HorizonName,
    PlanResult,
    RuntimeState,
    SecurityCheckReport,
)


def initial_runtime_state(case: CaseData) -> RuntimeState:
    """从算例配置生成初始实时设备状态快照。"""
    return RuntimeState(
        step_index=0,
        generator_on={g.id: bool(g.initial_on) for g in case.generators},
        generator_power_kw={g.id: float(g.initial_power_kw if g.initial_on else 0.0) for g in case.generators},
        generator_up_steps={g.id: int(g.initial_up_steps) for g in case.generators},
        generator_down_steps={g.id: int(g.initial_down_steps) for g in case.generators},
        battery_soc={b.id: float(b.initial_soc) for b in case.batteries},
        hydrogen_level_kg={h.id: round(h.tank.initial_level_fraction * h.tank.capacity_kg, 4) for h in case.hydrogen_systems},
        electrolyzer_on={h.id: bool(h.electrolyzer.initial_on) for h in case.hydrogen_systems},
        electrolyzer_power_kw={h.id: float(h.electrolyzer.initial_power_kw if h.electrolyzer.initial_on else 0.0) for h in case.hydrogen_systems},
        electrolyzer_up_steps={h.id: (1 if h.electrolyzer.initial_on else 0) for h in case.hydrogen_systems},
        fuel_cell_on={h.id: bool(h.fuel_cell.initial_on) for h in case.hydrogen_systems},
        fuel_cell_power_kw={h.id: float(h.fuel_cell.initial_power_kw if h.fuel_cell.initial_on else 0.0) for h in case.hydrogen_systems},
        fuel_cell_up_steps={h.id: (1 if h.fuel_cell.initial_on else 0) for h in case.hydrogen_systems},
    )


def _interp_series(values: list[float], target_len: int) -> list[float]:
    if not values:
        return [0.0] * target_len
    if len(values) == 1:
        return [round(float(values[0]), 4)] * target_len
    src_x = np.arange(len(values), dtype=float)
    dst_x = np.linspace(0.0, len(values) - 1, target_len)
    return [round(float(v), 4) for v in np.interp(dst_x, src_x, values)]


def extract_daily_guidance(
    weekly_plan: PlanResult,
    case: CaseData,
    day_index: int = 0,
) -> tuple[CoordinationGuidance, RuntimeState | None]:
    """从周前计划（168×1h）提取指定天（day_index）的日前引导目标、SOC/储氢参考走廊与起始状态。"""
    if not weekly_plan.dispatch:
        return CoordinationGuidance(source_plan_id=weekly_plan.plan_id, source_kind=HorizonName.weekly), None

    start_h = min(max(0, day_index * 24), max(0, len(weekly_plan.dispatch) - 24))
    end_h = min(start_h + 24, len(weekly_plan.dispatch))
    window_rows = weekly_plan.dispatch[start_h:end_h]

    daily_steps = Horizon.daily().steps
    gen_baseline: dict[str, list[float]] = {}
    for gen in case.generators:
        hourly_vals = [float(row.get("generators", {}).get(gen.id, {}).get("power_kw", 0.0)) for row in window_rows]
        gen_baseline[gen.id] = _interp_series(hourly_vals, daily_steps)

    # 提取周前对应日内 96 步储能 SOC 参考走廊、储能净功率基线及日末目标 SOC
    bat_soc_traj: dict[str, list[float]] = {}
    bat_pow_base: dict[str, list[float]] = {}
    bat_terminal_soc: dict[str, float] = {}
    last_row = window_rows[-1]
    for bat in case.batteries:
        hourly_soc = [
            min(
                bat.max_soc,
                max(
                    bat.min_soc,
                    float(row.get("batteries", {}).get(bat.id, {}).get("soc_kwh", bat.initial_soc * bat.capacity_kwh))
                    / bat.capacity_kwh,
                ),
            )
            for row in window_rows
        ]
        hourly_pow = [
            float(row.get("batteries", {}).get(bat.id, {}).get("discharge_kw", 0.0))
            - float(row.get("batteries", {}).get(bat.id, {}).get("charge_kw", 0.0))
            for row in window_rows
        ]
        bat_soc_traj[bat.id] = _interp_series(hourly_soc, daily_steps)
        bat_pow_base[bat.id] = _interp_series(hourly_pow, daily_steps)
        soc_kwh = float(last_row.get("batteries", {}).get(bat.id, {}).get("soc_kwh", bat.initial_soc * bat.capacity_kwh))
        bat_terminal_soc[bat.id] = round(min(bat.max_soc, max(bat.min_soc, soc_kwh / bat.capacity_kwh)), 4)

    h2_traj: dict[str, list[float]] = {}
    h2_terminal_kg: dict[str, float] = {}
    for hs in case.hydrogen_systems:
        hourly_h2 = [
            float(row.get("hydrogen", {}).get(hs.id, {}).get("level_kg", hs.tank.initial_level_fraction * hs.tank.capacity_kg))
            for row in window_rows
        ]
        h2_traj[hs.id] = _interp_series(hourly_h2, daily_steps)
        h2_terminal_kg[hs.id] = round(hourly_h2[-1], 4)

    guidance = CoordinationGuidance(
        source_plan_id=weekly_plan.plan_id,
        source_kind=HorizonName.weekly,
        window_start_step=start_h * 4,
        generator_baseline_kw=gen_baseline,
        battery_soc_trajectory=bat_soc_traj,
        battery_power_baseline_kw=bat_pow_base,
        hydrogen_level_trajectory=h2_traj,
        battery_terminal_soc=bat_terminal_soc,
        hydrogen_terminal_kg=h2_terminal_kg,
        battery_soc_weight=5.0,
        battery_trajectory_weight=1.2,
        battery_power_deviation_weight=0.10,
        hydrogen_level_weight=72.0,
        generator_deviation_weight=0.25,
    )

    # 若 day_index > 0，连续前推前一天末态作为次日初始实时状态
    init_state: RuntimeState | None = None
    if start_h > 0:
        running_state = initial_runtime_state(case)
        for idx in range(start_h):
            running_state = state_from_dispatch_row(
                weekly_plan.dispatch[idx], case, previous_state=running_state, step_index=(idx + 1) * 4
            )
        init_state = running_state

    return guidance, init_state


def extract_intraday_coordination(
    daily_plan: PlanResult,
    case: CaseData,
    start_step: int = 0,
    horizon_steps: int = 16,
    executed_before: list[dict[str, Any]] | None = None,
) -> tuple[CoordinationGuidance, RuntimeState | None]:
    """从日前计划（96×15min）提取日内滚动窗口（16×15min）的基线轨迹、日动作剩余配额与起始初态。"""
    if not daily_plan.dispatch:
        return (
            CoordinationGuidance(source_plan_id=daily_plan.plan_id, source_kind=HorizonName.daily, window_start_step=start_step),
            None,
        )

    n = len(daily_plan.dispatch)
    indices = [min(start_step + k, n - 1) for k in range(horizon_steps)]
    window_rows = [daily_plan.dispatch[i] for i in indices]

    gen_baseline: dict[str, list[float]] = {}
    for gen in case.generators:
        gen_baseline[gen.id] = [
            round(float(row.get("generators", {}).get(gen.id, {}).get("power_kw", 0.0)), 4) for row in window_rows
        ]

    # 核算当日 start_step 之前已消耗的储能等效循环次数，确保日内全天不突破 max_daily_cycles
    prior_rows = executed_before if executed_before is not None else daily_plan.dispatch[: min(start_step, n)]
    dt_prior = daily_plan.interval_minutes / 60.0 if daily_plan.interval_minutes > 0 else 0.25
    bat_remaining_cycles: dict[str, float] = {}
    bat_soc_traj: dict[str, list[float]] = {}
    bat_pow_base: dict[str, list[float]] = {}
    bat_terminal_soc: dict[str, float] = {}
    last_row = window_rows[-1]
    for bat in case.batteries:
        usable_kwh = max(1.0, (bat.max_soc - bat.min_soc) * bat.capacity_kwh)
        used_throughput = 0.0
        for row in prior_rows:
            b_row = row.get("batteries", {}).get(bat.id, {})
            used_throughput += 0.5 * (
                bat.charge_efficiency * float(b_row.get("charge_kw", 0.0)) * dt_prior
                + float(b_row.get("discharge_kw", 0.0)) * dt_prior / bat.discharge_efficiency
            )
        used_cycles = used_throughput / usable_kwh
        bat_remaining_cycles[bat.id] = round(max(0.15, bat.max_daily_cycles - used_cycles), 4)
        bat_soc_traj[bat.id] = [
            round(
                min(
                    bat.max_soc,
                    max(
                        bat.min_soc,
                        float(row.get("batteries", {}).get(bat.id, {}).get("soc_kwh", bat.initial_soc * bat.capacity_kwh))
                        / bat.capacity_kwh,
                    ),
                ),
                4,
            )
            for row in window_rows
        ]
        bat_pow_base[bat.id] = [
            round(
                float(row.get("batteries", {}).get(bat.id, {}).get("discharge_kw", 0.0))
                - float(row.get("batteries", {}).get(bat.id, {}).get("charge_kw", 0.0)),
                4,
            )
            for row in window_rows
        ]
        soc_kwh = float(last_row.get("batteries", {}).get(bat.id, {}).get("soc_kwh", bat.initial_soc * bat.capacity_kwh))
        bat_terminal_soc[bat.id] = round(min(bat.max_soc, max(bat.min_soc, soc_kwh / bat.capacity_kwh)), 4)

    h2_traj: dict[str, list[float]] = {}
    h2_terminal_kg: dict[str, float] = {}
    for hs in case.hydrogen_systems:
        vals = [
            round(
                float(row.get("hydrogen", {}).get(hs.id, {}).get("level_kg", hs.tank.initial_level_fraction * hs.tank.capacity_kg)),
                4,
            )
            for row in window_rows
        ]
        h2_traj[hs.id] = vals
        h2_terminal_kg[hs.id] = vals[-1]

    guidance = CoordinationGuidance(
        source_plan_id=daily_plan.plan_id,
        source_kind=HorizonName.daily,
        window_start_step=start_step,
        generator_baseline_kw=gen_baseline,
        battery_soc_trajectory=bat_soc_traj,
        battery_power_baseline_kw=bat_pow_base,
        hydrogen_level_trajectory=h2_traj,
        battery_terminal_soc=bat_terminal_soc,
        hydrogen_terminal_kg=h2_terminal_kg,
        battery_remaining_cycles=bat_remaining_cycles,
        battery_soc_weight=5.5,
        battery_trajectory_weight=1.5,
        battery_power_deviation_weight=0.15,
        hydrogen_level_weight=75.0,
        generator_deviation_weight=0.30,
    )

    derived_state: RuntimeState | None = None
    if start_step > 0:
        running_state = initial_runtime_state(case)
        for idx in range(min(start_step, n)):
            running_state = state_from_dispatch_row(
                daily_plan.dispatch[idx], case, previous_state=running_state, step_index=idx + 1
            )
        derived_state = running_state

    return guidance, derived_state


def extract_intraday_guidance(
    daily_plan: PlanResult,
    case: CaseData,
    start_step: int = 0,
    horizon_steps: int = 16,
) -> CoordinationGuidance:
    """从日前计划（96×15min）提取日内滚动窗口（16×15min）的参考基线与窗末能量目标。"""
    guidance, _ = extract_intraday_coordination(daily_plan, case, start_step=start_step, horizon_steps=horizon_steps)
    return guidance


def state_from_dispatch_row(
    row: dict[str, Any],
    case: CaseData,
    previous_state: RuntimeState | None = None,
    step_index: int = 0,
) -> RuntimeState:
    """根据已执行的单步调度结果前推生成下一时段的设备实时状态。"""
    prev = previous_state or initial_runtime_state(case)
    gen_on: dict[str, bool] = {}
    gen_p: dict[str, float] = {}
    gen_up: dict[str, int] = {}
    gen_dn: dict[str, int] = {}

    for gen in case.generators:
        g_row = row.get("generators", {}).get(gen.id, {})
        is_on = bool(round(float(g_row.get("on", 0))))
        pwr = float(g_row.get("power_kw", 0.0))
        prev_on = bool(prev.generator_on.get(gen.id, gen.initial_on))
        prev_up = int(prev.generator_up_steps.get(gen.id, gen.initial_up_steps))
        prev_dn = int(prev.generator_down_steps.get(gen.id, gen.initial_down_steps))
        gen_on[gen.id] = is_on
        gen_p[gen.id] = round(pwr, 4)
        if is_on:
            gen_up[gen.id] = prev_up + 1 if prev_on else 1
            gen_dn[gen.id] = 0
        else:
            gen_up[gen.id] = 0
            gen_dn[gen.id] = prev_dn + 1 if not prev_on else 1

    bat_soc: dict[str, float] = {}
    for bat in case.batteries:
        b_row = row.get("batteries", {}).get(bat.id, {})
        soc_kwh = float(b_row.get("soc_kwh", prev.battery_soc.get(bat.id, bat.initial_soc) * bat.capacity_kwh))
        bat_soc[bat.id] = round(min(bat.max_soc, max(bat.min_soc, soc_kwh / bat.capacity_kwh)), 5)

    h2_kg: dict[str, float] = {}
    ely_on: dict[str, bool] = {}
    ely_p: dict[str, float] = {}
    ely_up: dict[str, int] = {}
    fc_on: dict[str, bool] = {}
    fc_p: dict[str, float] = {}
    fc_up: dict[str, int] = {}
    for hs in case.hydrogen_systems:
        h_row = row.get("hydrogen", {}).get(hs.id, {})
        min_kg = hs.tank.min_level_fraction * hs.tank.capacity_kg
        max_kg = hs.tank.max_level_fraction * hs.tank.capacity_kg
        lvl = float(h_row.get("level_kg", prev.hydrogen_level_kg.get(hs.id, hs.tank.initial_level_fraction * hs.tank.capacity_kg)))
        h2_kg[hs.id] = round(min(max_kg, max(min_kg, lvl)), 5)
        e_is_on = bool(round(float(h_row.get("electrolyzer_on", 0))))
        f_is_on = bool(round(float(h_row.get("fuel_cell_on", 0))))
        ely_on[hs.id] = e_is_on
        ely_p[hs.id] = round(float(h_row.get("electrolyzer_kw", 0.0)), 4)
        ely_up[hs.id] = (int(prev.electrolyzer_up_steps.get(hs.id, 0)) + 1) if (e_is_on and prev.electrolyzer_on.get(hs.id)) else (1 if e_is_on else 0)
        fc_on[hs.id] = f_is_on
        fc_p[hs.id] = round(float(h_row.get("fuel_cell_kw", 0.0)), 4)
        fc_up[hs.id] = (int(prev.fuel_cell_up_steps.get(hs.id, 0)) + 1) if (f_is_on and prev.fuel_cell_on.get(hs.id)) else (1 if f_is_on else 0)

    return RuntimeState(
        step_index=step_index,
        generator_on=gen_on,
        generator_power_kw=gen_p,
        generator_up_steps=gen_up,
        generator_down_steps=gen_dn,
        battery_soc=bat_soc,
        hydrogen_level_kg=h2_kg,
        electrolyzer_on=ely_on,
        electrolyzer_power_kw=ely_p,
        electrolyzer_up_steps=ely_up,
        fuel_cell_on=fc_on,
        fuel_cell_power_kw=fc_p,
        fuel_cell_up_steps=fc_up,
    )


def compute_coordination_metrics(
    dispatch: list[dict[str, Any]],
    guidance: CoordinationGuidance | None,
    case: CaseData,
    *,
    parent_run_id: str | None = None,
    parent_module: str | None = None,
) -> dict[str, Any]:
    """量化评估周前→日前或日前→日内的跨层衔接精度，并输出上级参考曲线供前端叠加对比。"""
    if not dispatch or guidance is None or not guidance.source_plan_id:
        return {}

    n = len(dispatch)
    ref_diesel_kw: list[float] = []
    diesel_errs: list[float] = []
    for idx, row in enumerate(dispatch):
        actual_dg = sum(float(g.get("power_kw", 0.0)) for g in (row.get("generators") or {}).values())
        ref_dg = sum(
            float(series[min(idx, len(series) - 1)])
            for series in guidance.generator_baseline_kw.values()
            if series
        )
        ref_diesel_kw.append(round(ref_dg, 2))
        diesel_errs.append(abs(actual_dg - ref_dg))

    total_cap = sum(b.capacity_kwh for b in case.batteries)
    ref_soc_pct: list[float] = []
    soc_errs: list[float] = []
    if total_cap > 1e-6 and guidance.battery_soc_trajectory:
        for idx, row in enumerate(dispatch):
            act_kwh = sum(float((row.get("batteries") or {}).get(b.id, {}).get("soc_kwh", 0.0)) for b in case.batteries)
            ref_kwh = sum(
                float(guidance.battery_soc_trajectory[b.id][min(idx, len(guidance.battery_soc_trajectory[b.id]) - 1)]) * b.capacity_kwh
                for b in case.batteries
                if b.id in guidance.battery_soc_trajectory and guidance.battery_soc_trajectory[b.id]
            )
            act_pct = 100.0 * act_kwh / total_cap
            r_pct = 100.0 * ref_kwh / total_cap
            ref_soc_pct.append(round(r_pct, 2))
            soc_errs.append(abs(act_pct - r_pct))

    term_soc_err_pct = 0.0
    if total_cap > 1e-6 and guidance.battery_terminal_soc:
        last_row = dispatch[-1]
        act_kwh = sum(float((last_row.get("batteries") or {}).get(b.id, {}).get("soc_kwh", 0.0)) for b in case.batteries)
        tgt_kwh = sum(
            float(guidance.battery_terminal_soc.get(b.id, b.initial_soc)) * b.capacity_kwh
            for b in case.batteries
        )
        term_soc_err_pct = round(100.0 * (act_kwh - tgt_kwh) / total_cap, 2)

    ref_h2_kg: list[float] = []
    term_h2_err_kg = 0.0
    if case.hydrogen_systems and guidance.hydrogen_level_trajectory:
        hs0 = case.hydrogen_systems[0]
        series = guidance.hydrogen_level_trajectory.get(hs0.id, [])
        if series:
            ref_h2_kg = [round(float(series[min(i, len(series) - 1)]), 2) for i in range(n)]
            act_last = float((dispatch[-1].get("hydrogen") or {}).get(hs0.id, {}).get("level_kg", 0.0))
            tgt_last = float(guidance.hydrogen_terminal_kg.get(hs0.id, series[-1]))
            term_h2_err_kg = round(act_last - tgt_last, 3)

    return {
        "linked": True,
        "parent_run_id": parent_run_id or guidance.source_plan_id,
        "parent_module": parent_module or (guidance.source_kind.value if guidance.source_kind else None),
        "window_start_step": guidance.window_start_step,
        "diesel_mae_kw": round(sum(diesel_errs) / max(1, len(diesel_errs)), 2),
        "soc_traj_mae_pct": round(sum(soc_errs) / max(1, len(soc_errs)), 2) if soc_errs else 0.0,
        "terminal_soc_err_pct": term_soc_err_pct,
        "terminal_h2_err_kg": term_h2_err_kg,
        "remaining_cycles": guidance.battery_remaining_cycles,
        "ref_diesel_kw": ref_diesel_kw,
        "ref_soc_pct": ref_soc_pct,
        "ref_h2_kg": ref_h2_kg,
    }


def verify_plan_security(
    case: CaseData,
    dispatch: list[dict[str, Any]],
    interval_minutes: int | None = None,
) -> SecurityCheckReport:
    """独立于优化求解器的后验电网安全与设备能力校核器。"""
    if not dispatch:
        return SecurityCheckReport(
            passed=False,
            violations=["调度结果为空（求解器未在时限内找到可行解或模型不可行）"],
            max_power_imbalance_kw=0.0,
            min_reserve_slack_kw=0.0,
            min_grid_forming_slack_kw=0.0,
            max_lost_load_kw=0.0,
        )

    violations: list[str] = []
    max_imbalance = 0.0
    min_res_slack = float("inf")
    min_gf_slack = float("inf")
    max_lost = 0.0
    tol = 1e-2
    dt_h = (interval_minutes / 60.0) if (interval_minutes and interval_minutes > 0) else None
    prev_gen_p: dict[str, float] = {}
    prev_gen_on: dict[str, int] = {}

    for idx_row, row in enumerate(dispatch):
        t = int(row.get("step", idx_row))
        diesel_kw = sum(float(g.get("power_kw", 0.0)) for g in row.get("generators", {}).values())
        ren_kw = sum(float(v) for v in row.get("renewables", {}).values())
        bat_net = sum(float(b.get("discharge_kw", 0.0)) - float(b.get("charge_kw", 0.0)) for b in row.get("batteries", {}).values())
        h2_net = sum(
            float(h.get("fuel_cell_kw", 0.0)) - float(h.get("electrolyzer_kw", 0.0))
            for h in row.get("hydrogen", {}).values()
        )
        flex_kw = sum(float(v) for v in row.get("flexible_loads", {}).values())
        demand_kw = float(row.get("demand_kw", 0.0))
        imp_kw = float(row.get("grid_import_kw", 0.0))
        exp_kw = float(row.get("grid_export_kw", 0.0))
        lost_kw = float(row.get("lost_load_kw", 0.0))

        imbalance = abs((diesel_kw + ren_kw + bat_net + h2_net + imp_kw + lost_kw) - (demand_kw + flex_kw + exp_kw))
        max_imbalance = max(max_imbalance, imbalance)
        if imbalance > 0.5 and len(violations) < 12:
            violations.append(f"步长 {t} 功率不平衡 {imbalance:.2f} kW")

        if case.grid.islanded and (imp_kw > tol or exp_kw > tol) and len(violations) < 12:
            violations.append(f"步长 {t} 孤岛模式出现联络线越限交换")

        max_lost = max(max_lost, lost_kw)
        if lost_kw > tol and len(violations) < 12:
            violations.append(f"步长 {t} 发生失负荷 {lost_kw:.2f} kW")

        # 校核柴发最小/最大出力及爬坡安全边界
        for gen in case.generators:
            g_row = row.get("generators", {}).get(gen.id, {})
            g_on = int(round(float(g_row.get("on", 0))))
            g_p = float(g_row.get("power_kw", 0.0))
            if g_on == 1:
                if g_p < gen.min_power_kw - 0.5 or g_p > gen.max_power_kw + 0.5:
                    if len(violations) < 12:
                        violations.append(f"步长 {t} 柴发 {gen.id} 出力越限 ({g_p:.1f} kW)")
            elif g_p > 0.5 and len(violations) < 12:
                violations.append(f"步长 {t} 柴发 {gen.id} 停机状态存在非零出力 ({g_p:.1f} kW)")
            if idx_row > 0 and dt_h is not None and g_on == 1 and prev_gen_on.get(gen.id, 0) == 1:
                dp = g_p - prev_gen_p.get(gen.id, 0.0)
                if dp > gen.effective_ramp_up(dt_h) + 0.5 and len(violations) < 12:
                    violations.append(f"步长 {t} 柴发 {gen.id} 上爬坡越限 ({dp:.1f} kW)")
                elif -dp > gen.effective_ramp_down(dt_h) + 0.5 and len(violations) < 12:
                    violations.append(f"步长 {t} 柴发 {gen.id} 下爬坡越限 ({-dp:.1f} kW)")
            prev_gen_p[gen.id] = g_p
            prev_gen_on[gen.id] = g_on

        # 校核旋转备用裕度
        res_avail = float(row.get("reserve_kw", 0.0))
        res_req = float(row.get("reserve_required_kw", 0.0))
        res_slack = res_avail - res_req
        min_res_slack = min(min_res_slack, res_slack)
        if res_slack < -0.5 and len(violations) < 12:
            violations.append(f"步长 {t} 旋转备用不足 {abs(res_slack):.2f} kW")

        # 校核构网容量裕度
        gf_online = (
            sum(g.max_power_kw for g in case.generators if g.grid_forming and round(float(row.get("generators", {}).get(g.id, {}).get("on", 0))) == 1)
            + sum(b.max_discharge_kw for b in case.batteries if b.grid_forming)
            + sum(h.fuel_cell.max_power_kw for h in case.hydrogen_systems if h.fuel_cell.grid_forming and round(float(row.get("hydrogen", {}).get(h.id, {}).get("fuel_cell_on", 0))) == 1)
        )
        gf_req = max(case.security.min_grid_forming_kw, case.security.min_grid_forming_ratio * (demand_kw + flex_kw))
        gf_slack = gf_online - gf_req
        min_gf_slack = min(min_gf_slack, gf_slack)
        if gf_slack < -0.5 and len(violations) < 12:
            violations.append(f"步长 {t} 构网支撑容量不足 {abs(gf_slack):.2f} kW")

        # 校核电化学储能 SOC、充放互斥与氢能互斥/容量安全边界
        for bat in case.batteries:
            b_row = row.get("batteries", {}).get(bat.id, {})
            ch_kw = float(b_row.get("charge_kw", 0.0))
            dis_kw = float(b_row.get("discharge_kw", 0.0))
            if ch_kw > 0.1 and dis_kw > 0.1 and len(violations) < 12:
                violations.append(f"步长 {t} 储能 {bat.id} 存在同时充放电环流 ({ch_kw:.1f}/{dis_kw:.1f} kW)")
            soc_kwh = float(b_row.get("soc_kwh", bat.initial_soc * bat.capacity_kwh))
            if soc_kwh < bat.min_soc * bat.capacity_kwh - 0.5 or soc_kwh > bat.max_soc * bat.capacity_kwh + 0.5:
                if len(violations) < 12:
                    violations.append(f"步长 {t} 储能 {bat.id} SOC 越限 ({soc_kwh:.2f} kWh)")

        for hs in case.hydrogen_systems:
            h_row = row.get("hydrogen", {}).get(hs.id, {})
            lvl = float(h_row.get("level_kg", hs.tank.initial_level_fraction * hs.tank.capacity_kg))
            min_kg = hs.tank.min_level_fraction * hs.tank.capacity_kg
            max_kg = hs.tank.max_level_fraction * hs.tank.capacity_kg
            if lvl < min_kg - 0.05 or lvl > max_kg + 0.05:
                if len(violations) < 12:
                    violations.append(f"步长 {t} 储氢罐 {hs.id} 存量越限 ({lvl:.2f} kg)")
            if not hs.allow_simultaneous_operation:
                if float(h_row.get("electrolyzer_kw", 0.0)) > tol and float(h_row.get("fuel_cell_kw", 0.0)) > tol:
                    if len(violations) < 12:
                        violations.append(f"步长 {t} 氢能系统 {hs.id} 存在制氢与发电同时运行环流")

    return SecurityCheckReport(
        passed=len(violations) == 0,
        violations=violations,
        max_power_imbalance_kw=round(max_imbalance, 4),
        min_reserve_slack_kw=round(min_res_slack, 4),
        min_grid_forming_slack_kw=round(min_gf_slack, 4),
        max_lost_load_kw=round(max_lost, 4),
    )
