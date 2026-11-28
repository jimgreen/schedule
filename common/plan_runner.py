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
        model = build_dispatch_model(
            self.case,
            self.horizon,
            baseline=baseline,
            guidance=guidance,
            runtime_state=runtime_state,
            start_hour=start_hour,
            forecast_override=forecast_override,
        )
        build_sec = (datetime.now(timezone.utc) - t_build_0).total_seconds()
        n_vars = sum(len(v) for v in model.component_objects(Var, active=True))
        n_bins = sum(
            1
            for v in model.component_objects(Var, active=True)
            for idx in v
            if getattr(v[idx], "is_binary", lambda: False)()
        )
        n_cons = sum(len(c) for c in model.component_objects(Constraint, active=True))
        _emit(
            "INFO",
            "model_built",
            f"[3/6] MILP 建模完成 ({build_sec:.2f}s) | 步长 {self.horizon.steps}×{self.horizon.interval_minutes}m | 变量 {n_vars} (二进制 {n_bins}) · 约束 {n_cons}",
        )

        settings = self.solver_settings.model_copy(update={"name": self.solver_name})
        _emit(
            "INFO",
            "solver_started",
            f"[4/6] 调用求解器 {settings.name.upper()} | MIP Gap={settings.mip_gap:.3%} | 时限 {settings.time_limit_seconds:.0f}s",
        )
        if self.solver is None:
            report = SolverFactory.solve(model, settings)
        else:
            report = self.solver.solve(model)

        solved = report.termination.lower() in {"optimal", "feasible", "locallyoptimal", "maxtimelimit"}
        obj_txt = f"{report.objective:.2f}" if report.objective is not None else "—"
        _emit(
            "INFO" if solved else "ERROR",
            "solver_finished",
            f"[5/6] 求解器返回: {report.termination} ({report.elapsed_seconds:.2f}s) | 目标函数 {obj_txt}",
        )
        dispatch = self._extract_dispatch(model) if solved else []
        executed = dispatch[: self.horizon.execute_steps] if (self.horizon.execute_steps and dispatch) else dispatch
        fuel_summary = self._fuel_summary(model) if solved else FuelSummary(
            total_liters=0.0,
            interval_liters=[0.0] * self.horizon.steps,
            by_generator_liters={g.id: 0.0 for g in self.case.generators},
            cumulative_liters=[0.0] * self.horizon.steps,
        )
        metrics = compute_energy_metrics(self.case, dispatch, self.horizon.step_hours, fuel_summary)
        security_report = verify_plan_security(self.case, dispatch)
        _emit(
            "INFO" if security_report.passed else "WARN",
            "security_checked",
            f"[5/6] 后验安全校核: {'PASS' if security_report.passed else 'ALERT'} | 最大功率偏差 {security_report.max_power_imbalance_kw:.3f} kW | 最小备用余量 {security_report.min_reserve_slack_kw:.1f} kW",
        )

        terminal_state: RuntimeState | None = None
        if executed:
            ref_row = executed[-1]
            next_idx = window_start_step + len(executed)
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

    def _extract_dispatch(self, model: Any) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        dt = self.horizon.step_hours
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
            for gen in self.case.generators:
                row["generators"][gen.id] = {
                    "power_kw": round(_val(model.power[gen.id, t]), 4),
                    "on": round(_val(model.unit_on[gen.id, t])),
                    "fuel_lph": round(_val(model.fuel_lph[gen.id, t]), 4),
                }
            for ren in self.case.renewables:
                row["renewables"][ren.id] = round(_val(model.renewable_dispatch[ren.id, t]), 4)
                row["renewable_curtailment"][ren.id] = round(_val(model.renewable_curtailment[ren.id, t]), 4)
            total_bat_cap = sum(b.capacity_kwh for b in self.case.batteries)
            total_bat_soc_kwh = 0.0
            for bat in self.case.batteries:
                soc_kwh = _val(model.soc[bat.id, t])
                total_bat_soc_kwh += soc_kwh
                row["batteries"][bat.id] = {
                    "charge_kw": round(_val(model.charge[bat.id, t]), 4),
                    "discharge_kw": round(_val(model.discharge[bat.id, t]), 4),
                    "soc_kwh": round(soc_kwh, 4),
                    "soc_pct": round(100.0 * soc_kwh / bat.capacity_kwh, 2),
                    "reserve_kw": round(_val(model.battery_reserve[bat.id, t]), 4),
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

    def _fuel_summary(self, model: Any) -> FuelSummary:
        interval: list[float] = []
        by_generator = {gen.id: 0.0 for gen in self.case.generators}
        for t in model.T:
            total = 0.0
            for gen in self.case.generators:
                liters = _val(model.fuel_lph[gen.id, t]) * self.horizon.step_hours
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
