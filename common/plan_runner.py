from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from pyomo.environ import Var, Constraint, value

from .coordination import state_from_dispatch_row, verify_plan_security
from .milp_model import build_dispatch_model
from .schemas import (
    CaseData,
    CoordinationGuidance,
    EnergyMetrics,
    FuelSummary,
    Horizon,
    PlanResult,
    RuntimeState,
    SolverSettings,
)
from .solvers import SolverFactory


def _val(variable: Any) -> float:
    raw = value(variable, exception=False)
    return 0.0 if raw is None else float(raw)


def compute_energy_metrics(
    case: CaseData,
    dispatch: list[dict[str, Any]],
    step_hours: float,
    fuel_summary: FuelSummary,
) -> EnergyMetrics:
    """统计风-光-氢-储-柴-荷能源平衡、新能源优先消纳、减柴及综合运行成本核心指标。"""
    total_demand_kwh = 0.0
    total_flex_kwh = 0.0
    ren_avail_kwh = 0.0
    ren_used_kwh = 0.0
    wind_gen_kwh = 0.0
    pv_gen_kwh = 0.0
    ren_curt_kwh = 0.0
    diesel_kwh = 0.0
    bat_ch_kwh = 0.0
    bat_dis_kwh = 0.0
    ely_kwh = 0.0
    h2_prod_kg = 0.0
    h2_cons_kg = 0.0
    fc_kwh = 0.0
    lost_kwh = 0.0
    min_res_margin = float("inf")
    zero_diesel_steps = 0

    # 运行成本分项累计
    startup_shutdown_cost = 0.0
    storage_om_cost = 0.0
    curtail_cost = 0.0
    grid_net_cost = 0.0

    gen_map = {g.id: g for g in case.generators}
    ren_map = {r.id: r for r in case.renewables}
    bat_map = {b.id: b for b in case.batteries}
    h2_map = {h.id: h for h in case.hydrogen_systems}

    prev_gen_on = {g.id: bool(g.initial_on) for g in case.generators}
    prev_ely_on = {h.id: bool(h.electrolyzer.initial_on) for h in case.hydrogen_systems}
    prev_fc_on = {h.id: bool(h.fuel_cell.initial_on) for h in case.hydrogen_systems}

    for row in dispatch:
        total_demand_kwh += float(row.get("demand_kw", 0.0)) * step_hours
        total_flex_kwh += sum(float(v) for v in row.get("flexible_loads", {}).values()) * step_hours

        for rid, val in (row.get("renewables") or {}).items():
            kwh = float(val) * step_hours
            ren_used_kwh += kwh
            ren_obj = ren_map.get(rid)
            if rid == "wind" or (ren_obj and ren_obj.kind == "wind"):
                wind_gen_kwh += kwh
            elif rid == "pv" or (ren_obj and ren_obj.kind == "pv"):
                pv_gen_kwh += kwh

        for rid, val in (row.get("renewable_curtailment") or {}).items():
            ckwh = float(val) * step_hours
            ren_curt_kwh += ckwh
            ren_obj = ren_map.get(rid)
            c_pen = max(
                ren_obj.curtailment_cost_per_kwh if ren_obj else 0.0,
                case.security.renewable_curtailment_penalty,
            )
            curtail_cost += ckwh * c_pen

        step_ren_used = sum(float(v) for v in row.get("renewables", {}).values())
        step_ren_curt = sum(float(v) for v in row.get("renewable_curtailment", {}).values())
        ren_avail_kwh += (step_ren_used + step_ren_curt) * step_hours

        step_diesel = 0.0
        for gid, g_row in (row.get("generators") or {}).items():
            step_diesel += float(g_row.get("power_kw", 0.0))
            is_on = bool(round(float(g_row.get("on", 0))))
            g_obj = gen_map.get(gid)
            if g_obj is not None:
                if is_on and not prev_gen_on.get(gid, False):
                    startup_shutdown_cost += g_obj.startup_cost
                elif not is_on and prev_gen_on.get(gid, False):
                    startup_shutdown_cost += g_obj.shutdown_cost
            prev_gen_on[gid] = is_on
        diesel_kwh += step_diesel * step_hours
        if step_diesel <= 1e-3:
            zero_diesel_steps += 1

        for bid, b in (row.get("batteries") or {}).items():
            chg_kwh = float(b.get("charge_kw", 0.0)) * step_hours
            dis_kwh = float(b.get("discharge_kw", 0.0)) * step_hours
            bat_ch_kwh += chg_kwh
            bat_dis_kwh += dis_kwh
            b_obj = bat_map.get(bid)
            if b_obj is not None:
                storage_om_cost += b_obj.degradation_cost_per_kwh * (chg_kwh + dis_kwh)

        for hid, h in (row.get("hydrogen") or {}).items():
            e_kwh = float(h.get("electrolyzer_kw", 0.0)) * step_hours
            f_kwh = float(h.get("fuel_cell_kw", 0.0)) * step_hours
            ely_kwh += e_kwh
            fc_kwh += f_kwh
            h2_prod_kg += float(h.get("h2_produced_kg", 0.0))
            h2_cons_kg += float(h.get("h2_consumed_kg", 0.0))
            e_on = bool(round(float(h.get("electrolyzer_on", 0))))
            f_on = bool(round(float(h.get("fuel_cell_on", 0))))
            hs_obj = h2_map.get(hid)
            if hs_obj is not None:
                storage_om_cost += hs_obj.electrolyzer.om_cost_per_kwh * e_kwh + hs_obj.fuel_cell.om_cost_per_kwh * f_kwh
                if e_on and not prev_ely_on.get(hid, False):
                    startup_shutdown_cost += hs_obj.electrolyzer.startup_cost
                if f_on and not prev_fc_on.get(hid, False):
                    startup_shutdown_cost += hs_obj.fuel_cell.startup_cost
            prev_ely_on[hid] = e_on
            prev_fc_on[hid] = f_on

        if not case.grid.islanded:
            grid_net_cost += (
                float(row.get("grid_import_kw", 0.0)) * case.grid.import_price_per_kwh
                - float(row.get("grid_export_kw", 0.0)) * case.grid.export_price_per_kwh
            ) * step_hours

        lost_kwh += float(row.get("lost_load_kw", 0.0)) * step_hours
        margin = float(row.get("reserve_kw", 0.0)) - float(row.get("reserve_required_kw", 0.0))
        min_res_margin = min(min_res_margin, margin)

    if not dispatch:
        min_res_margin = 0.0

    # 燃油成本按每台柴发各自柴油价格精确计算
    fuel_cost = 0.0
    if fuel_summary.by_generator_liters:
        for gid, liters in fuel_summary.by_generator_liters.items():
            price = gen_map[gid].fuel_price_per_liter if gid in gen_map else case.fuel_price_per_liter
            fuel_cost += float(liters) * price
    else:
        fuel_cost = fuel_summary.total_liters * case.fuel_price_per_liter

    operating_cost = fuel_cost + startup_shutdown_cost + storage_om_cost + curtail_cost + grid_net_cost

    total_load_kwh = total_demand_kwh + total_flex_kwh
    total_served_load_kwh = max(0.0, total_load_kwh - lost_kwh)
    total_supply_kwh = max(1e-6, ren_used_kwh + diesel_kwh + fc_kwh)
    ren_pen_pct = min(100.0, 100.0 * (ren_used_kwh + fc_kwh) / total_supply_kwh) if total_supply_kwh > 1e-5 else 0.0
    ren_util_pct = 100.0 * ren_used_kwh / ren_avail_kwh if ren_avail_kwh > 1e-6 else 100.0
    curt_pct = 100.0 * ren_curt_kwh / ren_avail_kwh if ren_avail_kwh > 1e-6 else 0.0

    baseline_diesel_liters = total_served_load_kwh * case.security.baseline_diesel_l_per_kwh
    diesel_saved = max(0.0, baseline_diesel_liters - fuel_summary.total_liters)
    carbon_kg = fuel_summary.total_liters * case.security.diesel_carbon_kg_per_liter
    carbon_saved = diesel_saved * case.security.diesel_carbon_kg_per_liter
    zero_ratio = 100.0 * zero_diesel_steps / len(dispatch) if dispatch else 0.0

    return EnergyMetrics(
        total_demand_kwh=round(total_demand_kwh, 2),
        total_flexible_load_kwh=round(total_flex_kwh, 2),
        total_load_kwh=round(total_load_kwh, 2),
        total_renewable_available_kwh=round(ren_avail_kwh, 2),
        total_renewable_used_kwh=round(ren_used_kwh, 2),
        wind_generation_kwh=round(wind_gen_kwh, 2),
        pv_generation_kwh=round(pv_gen_kwh, 2),
        total_renewable_curtailed_kwh=round(ren_curt_kwh, 2),
        renewable_penetration_pct=round(ren_pen_pct, 2),
        renewable_utilization_pct=round(ren_util_pct, 2),
        curtailment_rate_pct=round(curt_pct, 2),
        diesel_generation_kwh=round(diesel_kwh, 2),
        diesel_liters=round(fuel_summary.total_liters, 2),
        estimated_diesel_saved_liters=round(diesel_saved, 2),
        carbon_emission_kg=round(carbon_kg, 2),
        carbon_reduced_kg=round(carbon_saved, 2),
        battery_charge_kwh=round(bat_ch_kwh, 2),
        battery_discharge_kwh=round(bat_dis_kwh, 2),
        electrolyzer_input_kwh=round(ely_kwh, 2),
        hydrogen_produced_kg=round(h2_prod_kg, 3),
        hydrogen_consumed_kg=round(h2_cons_kg, 3),
        fuel_cell_generation_kwh=round(fc_kwh, 2),
        lost_load_kwh=round(lost_kwh, 3),
        min_reserve_margin_kw=round(min_res_margin, 2),
        zero_diesel_steps=zero_diesel_steps,
        zero_diesel_ratio_pct=round(zero_ratio, 2),
        fuel_cost_cny=round(fuel_cost, 2),
        startup_shutdown_cost_cny=round(startup_shutdown_cost, 2),
        storage_om_cost_cny=round(storage_om_cost, 2),
        curtailment_cost_cny=round(curtail_cost, 2),
        operating_cost_cny=round(operating_cost, 2),
    )


def _interp_fuel_lph(gen: Any, power_kw: float) -> float:
    """按柴油机原始分段油耗曲线精确线性插值计算单机瞬时油耗 (L/h)。"""
    if power_kw <= 1e-6:
        return 0.0
    pts = gen.fuel_curve
    if power_kw <= pts[0].power_kw:
        return float(pts[0].liters_per_hour)
    for i in range(len(pts) - 1):
        p0, f0 = float(pts[i].power_kw), float(pts[i].liters_per_hour)
        p1, f1 = float(pts[i + 1].power_kw), float(pts[i + 1].liters_per_hour)
        if power_kw <= p1 + 1e-6:
            frac = (power_kw - p0) / max(1e-9, p1 - p0)
            return f0 + frac * (f1 - f0)
    return float(pts[-1].liters_per_hour)


def _compress_symmetric_case(
    case: CaseData,
    horizon: Horizon,
    guidance: CoordinationGuidance | None,
    runtime_state: RuntimeState | None,
    baseline: dict[str, list[float]] | None,
) -> tuple[
    CaseData,
    CoordinationGuidance | None,
    RuntimeState | None,
    dict[str, list[float]] | None,
    dict[str, list[Any]],
    dict[str, list[Any]],
    float,
]:
    """对动力学完全同构的对称电池组与对称柴发机组执行数学等价无损内部聚合，求解后再精确拆解还原。"""
    iv = horizon.interval_minutes
    eff_base = dict(guidance.generator_baseline_kw) if (guidance and guidance.generator_baseline_kw) else {}
    if baseline:
        eff_base.update(baseline)

    # 1. 同构电池聚合（动力学一致、初终态与引导一致）
    bat_groups: dict[tuple[Any, ...], list[Any]] = {}
    for b in case.batteries:
        init_soc = (
            float(runtime_state.battery_soc[b.id])
            if (runtime_state and b.id in runtime_state.battery_soc)
            else float(b.initial_soc)
        )
        term_soc = (
            float(guidance.battery_terminal_soc[b.id])
            if (guidance and b.id in guidance.battery_terminal_soc)
            else b.terminal_soc
        )
        rem_cyc = (
            round(float(guidance.battery_remaining_cycles[b.id]), 4)
            if (guidance and b.id in guidance.battery_remaining_cycles)
            else None
        )
        soc_traj = (
            tuple(round(float(x), 3) for x in guidance.battery_soc_trajectory[b.id])
            if (guidance and b.id in guidance.battery_soc_trajectory)
            else ()
        )
        # 若存在差异化单组功率基线则不聚合，保持逐组精确跟踪
        has_pow_base = bool(guidance and b.id in guidance.battery_power_baseline_kw)
        key = (
            b.id if has_pow_base else "hom",
            round(b.max_charge_kw / max(1e-6, b.capacity_kwh), 4),
            round(b.max_discharge_kw / max(1e-6, b.capacity_kwh), 4),
            round(b.charge_efficiency, 5),
            round(b.discharge_efficiency, 5),
            round(b.min_soc, 5),
            round(b.max_soc, 5),
            round(init_soc, 5),
            round(term_soc, 5) if term_soc is not None else None,
            round(b.max_daily_cycles, 5),
            round(b.degradation_cost_per_kwh, 5),
            round(b.reserve_duration_hours, 5),
            rem_cyc,
            soc_traj,
        )
        bat_groups.setdefault(key, []).append(b)

    agg_bats: list[Any] = []
    bat_map: dict[str, list[Any]] = {}
    for grp in bat_groups.values():
        if len(grp) == 1:
            agg_bats.append(grp[0])
            bat_map[grp[0].id] = [grp[0]]
        else:
            rep = grp[0].model_copy(deep=True)
            rep.capacity_kwh = round(sum(x.capacity_kwh for x in grp), 6)
            rep.max_charge_kw = round(sum(x.max_charge_kw for x in grp), 6)
            rep.max_discharge_kw = round(sum(x.max_discharge_kw for x in grp), 6)
            agg_bats.append(rep)
            bat_map[rep.id] = list(grp)

    orig_gf_bat = sum(b.max_discharge_kw for b in case.batteries if b.grid_forming)
    agg_gf_bat = sum(b.max_discharge_kw for b in agg_bats if b.grid_forming)
    gf_bat_bonus = round(orig_gf_bat - agg_gf_bat, 6)

    # 2. 同构柴油机组集群聚合（仅当参数、初态完全同构且无差异化单机基线时聚合）
    gen_groups: dict[tuple[Any, ...], list[Any]] = {}
    for g in case.generators:
        init_on = bool(runtime_state.generator_on[g.id]) if (runtime_state and g.id in runtime_state.generator_on) else bool(g.initial_on)
        init_p = float(runtime_state.generator_power_kw[g.id]) if (runtime_state and g.id in runtime_state.generator_power_kw) else (float(g.initial_power_kw) if init_on else 0.0)
        init_up = int(runtime_state.generator_up_steps[g.id]) if (runtime_state and g.id in runtime_state.generator_up_steps) else int(g.initial_up_steps)
        init_dn = int(runtime_state.generator_down_steps[g.id]) if (runtime_state and g.id in runtime_state.generator_down_steps) else int(g.initial_down_steps)
        has_base = g.id in eff_base
        # 仅对当前处于停机同构态且无单机基线的对称机群做集群聚合（确保拆解 100% 满足初始最小开停时长）
        can_cluster = (not init_on) and (not has_base)
        key = (
            "clu" if can_cluster else g.id,
            round(g.min_power_kw, 4),
            round(g.max_power_kw, 4),
            round(g.ramp_up_kw_per_hour, 4),
            round(g.ramp_down_kw_per_hour, 4),
            g.effective_min_up_steps(iv),
            g.effective_min_down_steps(iv),
            round(g.startup_cost, 4),
            round(g.shutdown_cost, 4),
            round(g.fuel_price_per_liter, 4),
            bool(g.grid_forming),
            tuple((round(p.power_kw, 4), round(p.liters_per_hour, 4)) for p in g.fuel_curve),
            init_on,
            round(init_p, 4),
            init_up,
            init_dn,
        )
        gen_groups.setdefault(key, []).append(g)

    agg_gens: list[Any] = []
    gen_map: dict[str, list[Any]] = {}
    for grp in gen_groups.values():
        rep = grp[0]
        agg_gens.append(rep)
        gen_map[rep.id] = list(grp)

    if len(agg_bats) == len(case.batteries) and len(agg_gens) == len(case.generators):
        return case, guidance, runtime_state, baseline, gen_map, bat_map, 0.0

    comp_case = case.model_copy(update={"batteries": agg_bats, "generators": agg_gens})

    comp_guidance = guidance
    if guidance is not None:
        new_b_term = {rep_id: guidance.battery_terminal_soc[grp[0].id] for rep_id, grp in bat_map.items() if grp[0].id in guidance.battery_terminal_soc}
        new_b_traj = {rep_id: guidance.battery_soc_trajectory[grp[0].id] for rep_id, grp in bat_map.items() if grp[0].id in guidance.battery_soc_trajectory}
        new_b_rem = {rep_id: guidance.battery_remaining_cycles[grp[0].id] for rep_id, grp in bat_map.items() if grp[0].id in guidance.battery_remaining_cycles}
        new_b_pow = {rep_id: guidance.battery_power_baseline_kw[grp[0].id] for rep_id, grp in bat_map.items() if len(grp) == 1 and grp[0].id in guidance.battery_power_baseline_kw}
        new_g_base = {rep_id: guidance.generator_baseline_kw[grp[0].id] for rep_id, grp in gen_map.items() if len(grp) == 1 and grp[0].id in guidance.generator_baseline_kw}
        comp_guidance = guidance.model_copy(
            update={
                "battery_terminal_soc": new_b_term,
                "battery_soc_trajectory": new_b_traj,
                "battery_remaining_cycles": new_b_rem,
                "battery_power_baseline_kw": new_b_pow,
                "generator_baseline_kw": new_g_base,
            }
        )

    comp_rt = runtime_state
    if runtime_state is not None:
        new_rt_soc = {rep_id: runtime_state.battery_soc[grp[0].id] for rep_id, grp in bat_map.items() if grp[0].id in runtime_state.battery_soc}
        new_rt_gon = {rep_id: runtime_state.generator_on[grp[0].id] for rep_id, grp in gen_map.items() if grp[0].id in runtime_state.generator_on}
        new_rt_gp = {rep_id: runtime_state.generator_power_kw[grp[0].id] for rep_id, grp in gen_map.items() if grp[0].id in runtime_state.generator_power_kw}
        new_rt_gup = {rep_id: runtime_state.generator_up_steps[grp[0].id] for rep_id, grp in gen_map.items() if grp[0].id in runtime_state.generator_up_steps}
        new_rt_gdn = {rep_id: runtime_state.generator_down_steps[grp[0].id] for rep_id, grp in gen_map.items() if grp[0].id in runtime_state.generator_down_steps}
        comp_rt = runtime_state.model_copy(
            update={
                "battery_soc": new_rt_soc,
                "generator_on": new_rt_gon,
                "generator_power_kw": new_rt_gp,
                "generator_up_steps": new_rt_gup,
                "generator_down_steps": new_rt_gdn,
            }
        )

    comp_base = (
        {rep_id: baseline[grp[0].id] for rep_id, grp in gen_map.items() if len(grp) == 1 and grp[0].id in baseline}
        if baseline
        else None
    )
    return comp_case, comp_guidance, comp_rt, comp_base, gen_map, bat_map, gf_bat_bonus


class PlanRunner:
    """统一 MILP 调度求解执行器，支撑周前、日前与日内滚动三层协同。"""

    def __init__(
        self,
        case: CaseData,
        horizon: Horizon,
        solver_name: str = "highs",
        solver: Any = None,
        solver_settings: SolverSettings | None = None,
    ):
        self.case = case
        self.horizon = horizon
        self.solver_name = solver_name
        self.solver = solver
        self.solver_settings = solver_settings or SolverSettings(name=solver_name)

    def run(
        self,
        baseline: dict[str, list[float]] | None = None,
        guidance: CoordinationGuidance | None = None,
        runtime_state: RuntimeState | None = None,
        start_hour: float = 0.0,
        window_start_step: int = 0,
        forecast_override: dict[str, list[float]] | None = None,
        progress_callback: Callable[[str, str, str], None] | None = None,
    ) -> PlanResult:
        def _emit(level: str, event: str, msg: str) -> None:
            if progress_callback is not None:
                try:
                    progress_callback(level, event, msg)
                except Exception:
                    pass

        t_build_0 = datetime.now(timezone.utc)
        comp_case, comp_guidance, comp_rt, comp_base, gen_map, bat_map, gf_bonus = _compress_symmetric_case(
            self.case, self.horizon, guidance, runtime_state, baseline
        )
        clustered_counts = {rep_id: len(grp) for rep_id, grp in gen_map.items() if len(grp) > 1}

        def _build(strict_zero_slack: bool, excl_steps: set[int] | None = None) -> Any:
            return build_dispatch_model(
                comp_case,
                self.horizon,
                baseline=comp_base,
                guidance=comp_guidance,
                runtime_state=comp_rt,
                start_hour=start_hour,
                forecast_override=forecast_override,
                strict_zero_slack=strict_zero_slack,
                force_battery_excl_steps=excl_steps,
                grid_forming_bat_bonus_kw=gf_bonus,
                clustered_gen_counts=clustered_counts,
            )

        # 阶段 1：严格零失荷/零缺口模式（消除 20,000 大 M 数值病态与全停机伪可行陷阱）
        model = _build(strict_zero_slack=True)
        build_sec = (datetime.now(timezone.utc) - t_build_0).total_seconds()
        n_vars = sum(len(v) for v in model.component_objects(Var, active=True))
        n_ints = sum(
            1
            for v in model.component_objects(Var, active=True)
            for idx in v
            if getattr(v[idx], "is_binary", lambda: False)() or getattr(v[idx], "is_integer", lambda: False)()
        )
        n_cons = sum(len(c) for c in model.component_objects(Constraint, active=True))
        agg_note = ""
        if len(comp_case.batteries) < len(self.case.batteries) or len(comp_case.generators) < len(self.case.generators):
            agg_note = f" · 同构无损聚合(柴发{len(self.case.generators)}→{len(comp_case.generators)} / 储能{len(self.case.batteries)}→{len(comp_case.batteries)})"
        _emit(
            "INFO",
            "model_built",
            f"[3/6] MILP 建模完成 ({build_sec:.2f}s) | 步长 {self.horizon.steps}×{self.horizon.interval_minutes}m | 变量 {n_vars} (整数 {n_ints}) · 约束 {n_cons}{agg_note}",
        )

        settings = self.solver_settings.model_copy(update={"name": self.solver_name})
        _emit(
            "INFO",
            "solver_started",
            f"[4/6] 调用求解器 {settings.name.upper()} | MIP Gap={settings.mip_gap:.3%} | 时限 {settings.time_limit_seconds:.0f}s",
        )

        def _solve_once(m_obj: Any) -> Any:
            if self.solver is None:
                return SolverFactory.solve(m_obj, settings)
            return self.solver.solve(m_obj)

        report = _solve_once(model)
        # 若严格零失荷阶段判定不可行，自动回退至允许应急松弛阶段以暴露真实缺口
        if report.termination.lower() in {"infeasible", "infeasibleorunbounded"}:
            _emit("WARN", "solver_fallback", "[4/6] 严格零失荷边界不可行，自动切入应急松弛模式求解以识别安全缺口…")
            model = _build(strict_zero_slack=False)
            report = _solve_once(model)

        has_solution = report.objective is not None
        solved = (
            report.termination.lower() in {"optimal", "feasible", "locallyoptimal", "maxtimelimit"}
            and has_solution
        )

        # 惰性防环流复检：若极少数非余电时段出现电池同时充放，仅对违规时段补充严格二进制互斥并精修一次
        if solved and len(comp_case.batteries) > 0:
            sim_steps = {
                int(t)
                for t in model.T
                if any(_val(model.charge[b, t]) > 0.1 and _val(model.discharge[b, t]) > 0.1 for b in model.B)
            }
            if sim_steps:
                _emit("INFO", "battery_excl_refine", f"[4/6] 检测到 {len(sim_steps)} 个时段存在电池充放并存，补加精确互斥约束重算…")
                model_ref = _build(strict_zero_slack=(report.termination.lower() not in {"infeasible", "infeasibleorunbounded"}), excl_steps=sim_steps)
                report_ref = _solve_once(model_ref)
                if report_ref.objective is not None and report_ref.termination.lower() in {"optimal", "feasible", "locallyoptimal", "maxtimelimit"}:
                    model = model_ref
                    report = report_ref
                    solved = True
                else:
                    msg_ref = f"[4/6] 电池防环流互斥重算失败（termination={report_ref.termination}），已沿用原解"
                    _emit("WARN", "battery_excl_refine_failed", msg_ref)
                    from common.runtime_log import get_runtime_logger
                    rlog = get_runtime_logger()
                    if rlog is not None:
                        rlog.log("WARNING", "optimizer", "battery_excl_refine_failed", msg_ref)

        obj_txt = f"{report.objective:.2f}" if report.objective is not None else "—"
        if not solved and report.termination.lower() == "maxtimelimit":
            _emit(
                "ERROR",
                "solver_finished",
                f"[5/6] 求解器在时限内未找到可行解: {report.termination} ({report.elapsed_seconds:.2f}s) | 已拦截空解写入",
            )
        else:
            _emit(
                "INFO" if solved else "ERROR",
                "solver_finished",
                f"[5/6] 求解器返回: {report.termination} ({report.elapsed_seconds:.2f}s) | 目标函数 {obj_txt}",
            )
        dispatch = self._extract_dispatch(model, gen_map=gen_map, bat_map=bat_map) if solved else []
        # 仅对含首步滚动执行窗口（如日内 execute_steps=1）的场景填充 executed_dispatch，避免周前/日前整表翻倍冗余存盘
        executed = dispatch[: self.horizon.execute_steps] if (self.horizon.execute_steps and dispatch) else []
        fuel_summary = self._fuel_summary_from_dispatch(dispatch) if solved else FuelSummary(
            total_liters=0.0,
            interval_liters=[0.0] * self.horizon.steps,
            by_generator_liters={g.id: 0.0 for g in self.case.generators},
            cumulative_liters=[0.0] * self.horizon.steps,
        )
        metrics = compute_energy_metrics(self.case, dispatch, self.horizon.step_hours, fuel_summary)
        security_report = verify_plan_security(self.case, dispatch, interval_minutes=self.horizon.interval_minutes)
        viol_preview = ""
        if not security_report.passed and getattr(security_report, "violations", None):
            viol_preview = " | 越限项: " + " ; ".join(str(v) for v in security_report.violations[:4])
        sec_msg = (
            f"[5/6] 后验安全校核: {'PASS' if security_report.passed else 'ALERT'} "
            f"| 最大功率偏差 {security_report.max_power_imbalance_kw:.3f} kW "
            f"| 最小备用余量 {security_report.min_reserve_slack_kw:.1f} kW{viol_preview}"
        )
        _emit("INFO" if security_report.passed else "WARN", "security_checked", sec_msg)
        if not security_report.passed:
            from common.runtime_log import get_runtime_logger
            rlog = get_runtime_logger()
            if rlog is not None:
                rlog.log("WARNING", "security", "security_alert", sec_msg)

        terminal_state: RuntimeState | None = None
        ref_slice = executed if executed else dispatch
        if ref_slice:
            ref_row = ref_slice[-1]
            next_idx = window_start_step + len(ref_slice)
            terminal_state = state_from_dispatch_row(ref_row, self.case, previous_state=runtime_state, step_index=next_idx)

        return PlanResult(
            plan_id=f"{self.horizon.name.value}-{uuid.uuid4().hex[:10]}",
            kind=self.horizon.name,
            horizon_steps=self.horizon.steps,
            interval_minutes=self.horizon.interval_minutes,
            status="solved" if solved else "not_solved",
            parent_plan_id=guidance.source_plan_id if guidance else None,
            window_start_step=window_start_step,
            dispatch=dispatch,
            executed_dispatch=executed,
            fuel_summary=fuel_summary,
            energy_metrics=metrics,
            security_report=security_report,
            terminal_state=terminal_state,
            solver_report=report,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    def _extract_dispatch(
        self,
        model: Any,
        *,
        gen_map: dict[str, list[Any]] | None = None,
        bat_map: dict[str, list[Any]] | None = None,
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        dt = self.horizon.step_hours
        g_map = gen_map or {g.id: [g] for g in self.case.generators}
        b_map = bat_map or {b.id: [b] for b in self.case.batteries}

        # 对集群柴油机群执行 FIFO 轮换拆解，严格保持每台单机的最小开停时长与均载出力
        cluster_state: dict[str, dict[str, tuple[bool, int]]] = {}
        for rep_id, grp in g_map.items():
            if len(grp) > 1:
                cluster_state[rep_id] = {g.id: (False, 999) for g in grp}

        total_bat_cap = sum(b.capacity_kwh for b in self.case.batteries)

        for t in model.T:
            ti = int(t)
            row: dict[str, Any] = {
                "step": ti,
                "generators": {},
                "renewables": {},
                "renewable_curtailment": {},
                "batteries": {},
                "hydrogen": {},
                "flexible_loads": {},
            }
            for rep_id, grp in g_map.items():
                if len(grp) == 1:
                    g = grp[0]
                    p_kw = _val(model.power[rep_id, t])
                    on_i = int(round(_val(model.unit_on[rep_id, t])))
                    f_lph = _val(model.fuel_lph[rep_id, t])
                    if on_i == 1 and p_kw > 1e-6:
                        # 按原始精确分段油耗曲线回算，消除任何下凸包微小偏差
                        f_lph = _interp_fuel_lph(g, p_kw)
                    row["generators"][g.id] = {
                        "power_kw": round(p_kw, 4),
                        "on": on_i,
                        "fuel_lph": round(f_lph, 4),
                    }
                else:
                    n_target = max(0, min(len(grp), int(round(_val(model.unit_on[rep_id, t])))))
                    tot_p = _val(model.power[rep_id, t])
                    st_dict = cluster_state[rep_id]
                    on_ids = [g.id for g in grp if st_dict[g.id][0]]
                    off_ids = [g.id for g in grp if not st_dict[g.id][0]]
                    if n_target > len(on_ids):
                        # 优先启动停机最久的机组
                        off_ids.sort(key=lambda gid: (-st_dict[gid][1], gid))
                        turn_on = set(off_ids[: n_target - len(on_ids)])
                        next_on = set(on_ids) | turn_on
                    elif n_target < len(on_ids):
                        # 优先停掉已运行最久的机组
                        on_ids.sort(key=lambda gid: (-st_dict[gid][1], gid))
                        turn_off = set(on_ids[: len(on_ids) - n_target])
                        next_on = set(on_ids) - turn_off
                    else:
                        next_on = set(on_ids)

                    each_p = (tot_p / len(next_on)) if next_on else 0.0
                    for g in grp:
                        was_on, dur = st_dict[g.id]
                        is_on = g.id in next_on
                        st_dict[g.id] = (is_on, (dur + 1) if (is_on == was_on) else 1)
                        p_i = each_p if is_on else 0.0
                        f_i = _interp_fuel_lph(g, p_i) if is_on else 0.0
                        row["generators"][g.id] = {
                            "power_kw": round(p_i, 4),
                            "on": 1 if is_on else 0,
                            "fuel_lph": round(f_i, 4),
                        }

            for ren in self.case.renewables:
                row["renewables"][ren.id] = round(_val(model.renewable_dispatch[ren.id, t]), 4)
                row["renewable_curtailment"][ren.id] = round(_val(model.renewable_curtailment[ren.id, t]), 4)

            total_bat_soc_kwh = 0.0
            for rep_id, grp in b_map.items():
                agg_ch = _val(model.charge[rep_id, t])
                agg_dis = _val(model.discharge[rep_id, t])
                agg_soc = _val(model.soc[rep_id, t])
                agg_res = _val(model.battery_reserve[rep_id, t])
                agg_cap = sum(b.capacity_kwh for b in grp)
                for bat in grp:
                    w = (bat.capacity_kwh / agg_cap) if agg_cap > 1e-6 else (1.0 / len(grp))
                    soc_kwh = agg_soc * w
                    total_bat_soc_kwh += soc_kwh
                    row["batteries"][bat.id] = {
                        "charge_kw": round(agg_ch * w, 4),
                        "discharge_kw": round(agg_dis * w, 4),
                        "soc_kwh": round(soc_kwh, 4),
                        "soc_pct": round(100.0 * soc_kwh / bat.capacity_kwh, 2),
                        "reserve_kw": round(agg_res * w, 4),
                    }

            for hs in self.case.hydrogen_systems:
                ely_p = _val(model.ely_power[hs.id, t])
                fc_p = _val(model.fc_power[hs.id, t])
                lvl_kg = _val(model.h2_level[hs.id, t])
                prod_rate = ely_p / hs.electrolyzer.kwh_per_kg_h2
                cons_rate = fc_p * hs.fuel_cell.kg_h2_per_kwh
                row["hydrogen"][hs.id] = {
                    "electrolyzer_kw": round(ely_p, 4),
                    "electrolyzer_on": round(_val(model.ely_on[hs.id, t])),
                    "fuel_cell_kw": round(fc_p, 4),
                    "fuel_cell_on": round(_val(model.fc_on[hs.id, t])),
                    "level_kg": round(lvl_kg, 4),
                    "level_pct": round(100.0 * lvl_kg / hs.tank.capacity_kg, 2),
                    "h2_produced_kg": round(prod_rate * dt, 4),
                    "h2_consumed_kg": round(cons_rate * dt, 4),
                    "h2_prod_rate_kg_h": round(prod_rate, 4),
                    "h2_cons_rate_kg_h": round(cons_rate, 4),
                    "reserve_kw": round(_val(model.fc_reserve[hs.id, t]), 4),
                }
            for flex in self.case.flexible_loads:
                row["flexible_loads"][flex.id] = round(_val(model.flex_power[flex.id, t]), 4)

            ren_total_kw = sum(row["renewables"].values())
            row.update(
                {
                    "renewable_total_kw": round(ren_total_kw, 4),
                    "battery_soc_weighted_pct": round(100.0 * total_bat_soc_kwh / total_bat_cap, 2) if total_bat_cap > 1e-6 else 0.0,
                    "grid_import_kw": round(_val(model.grid_import[t]), 4),
                    "grid_export_kw": round(_val(model.grid_export[t]), 4),
                    "reserve_kw": round(_val(model.reserve[t]), 4),
                    "reserve_required_kw": round(_val(model.reserve_required[t]), 4),
                    "reserve_shortfall_kw": round(_val(model.reserve_shortfall[t]), 4),
                    "lost_load_kw": round(_val(model.lost_load[t]), 4),
                    "demand_kw": round(model._forecast["demand_kw"][ti], 4),
                    "wind_available_kw": round(model._forecast["wind_kw"][ti], 4),
                    "pv_available_kw": round(model._forecast["pv_kw"][ti], 4),
                }
            )
            rows.append(row)
        return rows

    def _fuel_summary_from_dispatch(self, dispatch: list[dict[str, Any]]) -> FuelSummary:
        interval: list[float] = []
        by_generator = {gen.id: 0.0 for gen in self.case.generators}
        dt = self.horizon.step_hours
        for row in dispatch:
            total = 0.0
            for gen in self.case.generators:
                liters = float((row.get("generators") or {}).get(gen.id, {}).get("fuel_lph", 0.0)) * dt
                by_generator[gen.id] += liters
                total += liters
            interval.append(round(total, 4))
        cumulative: list[float] = []
        running = 0.0
        for liters in interval:
            running += liters
            cumulative.append(round(running, 4))
        return FuelSummary(
            total_liters=round(sum(interval), 4),
            interval_liters=interval,
            by_generator_liters={key: round(val, 4) for key, val in by_generator.items()},
            cumulative_liters=cumulative,
        )
