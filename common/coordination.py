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
        fuel_cell_on={h.id: bool(h.fuel_cell.initial_on) for h in case.hydrogen_systems},
        fuel_cell_power_kw={h.id: float(h.fuel_cell.initial_power_kw if h.fuel_cell.initial_on else 0.0) for h in case.hydrogen_systems},
    )


def extract_daily_guidance(
    weekly_plan: PlanResult,
    case: CaseData,
    day_index: int = 0,
) -> tuple[CoordinationGuidance, RuntimeState | None]:
    """从周前计划（168×1h）提取指定天（day_index）的日前引导目标与起始状态。"""
    if not weekly_plan.dispatch:
        return CoordinationGuidance(source_plan_id=weekly_plan.plan_id, source_kind=HorizonName.weekly), None

    start_h = min(max(0, day_index * 24), max(0, len(weekly_plan.dispatch) - 24))
    end_h = min(start_h + 24, len(weekly_plan.dispatch))
    window_rows = weekly_plan.dispatch[start_h:end_h]

    # 将 24 小时柴油机基线插值/展开到 96 个 15 分钟步长
    daily_steps = Horizon.daily().steps
    gen_baseline: dict[str, list[float]] = {}
    for gen in case.generators:
        hourly_vals = [float(row.get("generators", {}).get(gen.id, {}).get("power_kw", 0.0)) for row in window_rows]
        if len(hourly_vals) >= 2:
            src_x = np.arange(len(hourly_vals), dtype=float)
            dst_x = np.linspace(0.0, len(hourly_vals) - 1, daily_steps)
            gen_baseline[gen.id] = [round(float(v), 4) for v in np.interp(dst_x, src_x, hourly_vals)]
        else:
            fill = hourly_vals[0] if hourly_vals else 0.0
            gen_baseline[gen.id] = [round(fill, 4)] * daily_steps

    # 提取当天末态储能 SOC 与储氢量作为日前调度软引导目标
    last_row = window_rows[-1]
    bat_terminal_soc: dict[str, float] = {}
    for bat in case.batteries:
        soc_kwh = float(last_row.get("batteries", {}).get(bat.id, {}).get("soc_kwh", bat.initial_soc * bat.capacity_kwh))
        bat_terminal_soc[bat.id] = round(min(bat.max_soc, max(bat.min_soc, soc_kwh / bat.capacity_kwh)), 4)

    h2_terminal_kg: dict[str, float] = {}
    for hs in case.hydrogen_systems:
        h2_kg = float(
            last_row.get("hydrogen", {}).get(hs.id, {}).get("level_kg", hs.tank.initial_level_fraction * hs.tank.capacity_kg)
        )
        h2_terminal_kg[hs.id] = round(h2_kg, 4)

    guidance = CoordinationGuidance(
        source_plan_id=weekly_plan.plan_id,
        source_kind=HorizonName.weekly,
        window_start_step=start_h * 4,
        generator_baseline_kw=gen_baseline,
        battery_terminal_soc=bat_terminal_soc,
        hydrogen_terminal_kg=h2_terminal_kg,
        battery_soc_weight=5.0,
        hydrogen_level_weight=72.0,
        generator_deviation_weight=0.25,
    )

    # 若 day_index > 0，提取前一天末态作为次日初始实时状态
    init_state: RuntimeState | None = None
    if start_h > 0:
        prev_row = weekly_plan.dispatch[start_h - 1]
        init_state = state_from_dispatch_row(prev_row, case, step_index=start_h * 4)

    return guidance, init_state


def extract_intraday_guidance(
    daily_plan: PlanResult,
    case: CaseData,
    start_step: int = 0,
    horizon_steps: int = 16,
) -> CoordinationGuidance:
    """从日前计划（96×15min）提取日内滚动窗口（16×15min）的参考基线与窗末能量目标。"""
    if not daily_plan.dispatch:
        return CoordinationGuidance(source_plan_id=daily_plan.plan_id, source_kind=HorizonName.daily, window_start_step=start_step)

    n = len(daily_plan.dispatch)
    indices = [min(start_step + k, n - 1) for k in range(horizon_steps)]
    window_rows = [daily_plan.dispatch[i] for i in indices]

    gen_baseline: dict[str, list[float]] = {}
    for gen in case.generators:
        gen_baseline[gen.id] = [
            round(float(row.get("generators", {}).get(gen.id, {}).get("power_kw", 0.0)), 4) for row in window_rows
        ]

    last_row = window_rows[-1]
    bat_terminal_soc: dict[str, float] = {}
    for bat in case.batteries:
        soc_kwh = float(last_row.get("batteries", {}).get(bat.id, {}).get("soc_kwh", bat.initial_soc * bat.capacity_kwh))
        bat_terminal_soc[bat.id] = round(min(bat.max_soc, max(bat.min_soc, soc_kwh / bat.capacity_kwh)), 4)

    h2_terminal_kg: dict[str, float] = {}
    for hs in case.hydrogen_systems:
        h2_kg = float(
            last_row.get("hydrogen", {}).get(hs.id, {}).get("level_kg", hs.tank.initial_level_fraction * hs.tank.capacity_kg)
        )
        h2_terminal_kg[hs.id] = round(h2_kg, 4)

    return CoordinationGuidance(
        source_plan_id=daily_plan.plan_id,
        source_kind=HorizonName.daily,
        window_start_step=start_step,
        generator_baseline_kw=gen_baseline,
        battery_terminal_soc=bat_terminal_soc,
        hydrogen_terminal_kg=h2_terminal_kg,
        battery_soc_weight=5.5,
        hydrogen_level_weight=75.0,
        generator_deviation_weight=0.30,
    )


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
    fc_on: dict[str, bool] = {}
    fc_p: dict[str, float] = {}
    for hs in case.hydrogen_systems:
        h_row = row.get("hydrogen", {}).get(hs.id, {})
        min_kg = hs.tank.min_level_fraction * hs.tank.capacity_kg
        max_kg = hs.tank.max_level_fraction * hs.tank.capacity_kg
        lvl = float(h_row.get("level_kg", prev.hydrogen_level_kg.get(hs.id, hs.tank.initial_level_fraction * hs.tank.capacity_kg)))
        h2_kg[hs.id] = round(min(max_kg, max(min_kg, lvl)), 5)
        ely_on[hs.id] = bool(round(float(h_row.get("electrolyzer_on", 0))))
        ely_p[hs.id] = round(float(h_row.get("electrolyzer_kw", 0.0)), 4)
        fc_on[hs.id] = bool(round(float(h_row.get("fuel_cell_on", 0))))
        fc_p[hs.id] = round(float(h_row.get("fuel_cell_kw", 0.0)), 4)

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
        fuel_cell_on=fc_on,
        fuel_cell_power_kw=fc_p,
    )


def verify_plan_security(case: CaseData, dispatch: list[dict[str, Any]]) -> SecurityCheckReport:
    """独立于优化求解器的后验电网安全与设备能力校核器。"""
    violations: list[str] = []
    max_imbalance = 0.0
    min_res_slack = float("inf")
    min_gf_slack = float("inf")
    max_lost = 0.0
    tol = 1e-2

    for row in dispatch:
        t = int(row.get("step", 0))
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

        # 校核电化学储能 SOC 与氢能互斥/容量安全边界
        for bat in case.batteries:
            b_row = row.get("batteries", {}).get(bat.id, {})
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

    if not dispatch:
        min_res_slack = 0.0
        min_gf_slack = 0.0

    return SecurityCheckReport(
        passed=len(violations) == 0,
        violations=violations,
        max_power_imbalance_kw=round(max_imbalance, 4),
        min_reserve_slack_kw=round(min_res_slack, 4),
        min_grid_forming_slack_kw=round(min_gf_slack, 4),
        max_lost_load_kw=round(max_lost, 4),
    )
