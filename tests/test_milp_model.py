from pyomo.environ import value

from common.milp_model import build_dispatch_model
from common.plan_runner import PlanRunner
from common.sample_data import default_case
from common.schemas import Horizon, HorizonName, SolverSettings
from common.solvers import SolverFactory


def test_model_has_wind_pv_hydrogen_storage_diesel_and_security_components():
    case = default_case()
    model = build_dispatch_model(case, case.horizons["weekly"])
    for attr in (
        "unit_on",
        "convex_fuel_epigraph",
        "fuel_lph",
        "generator_min_power",
        "generator_max_power",
        "renewable_dispatch",
        "soc_transition",
        "battery_reserve_energy",
        "ely_power",
        "fc_power",
        "h2_balance",
        "hydrogen_exclusive",
        "power_balance",
        "reserve_requirement",
        "grid_forming_ratio_req",
    ):
        assert hasattr(model, attr), f"模型缺少关键组件: {attr}"
    assert model.T.last() == 167


def test_piecewise_linear_fuel_curve_is_exact_at_interior_points():
    """验证区间凸组合分段线性油耗在段内中间出力点精确插值（修复旧 SOS2 缺陷）。"""
    case = default_case()
    # 构造仅由 1 台柴油机独立供电 155 kW 的 2 步场景（落在 [120, 190] 段中间）
    gen = case.generators[0].model_copy(update={"initial_on": True, "initial_power_kw": 155.0})
    simple_case = case.model_copy(
        update={
            "generators": [gen],
            "renewables": [],
            "batteries": [],
            "hydrogen_systems": [],
            "flexible_loads": [],
            "forecast": case.forecast.model_copy(
                update={"demand_kw": [155.0, 155.0], "wind_kw": [0.0, 0.0], "pv_kw": [0.0, 0.0]}
            ),
        }
    )
    horizon = Horizon(name=HorizonName.hourly, steps=2, interval_minutes=60)
    model = build_dispatch_model(simple_case, horizon)
    report = SolverFactory.solve(model, SolverSettings(name="highs", mip_gap=0.0))
    assert report.termination.lower() == "optimal"

    # (120, 31.0) -> (190, 47.5)，在 155 kW（正中点）的精确线性插值为 39.25 L/h
    p0 = float(value(model.power[gen.id, 0]))
    f0 = float(value(model.fuel_lph[gen.id, 0]))
    assert abs(p0 - 155.0) < 1e-4
    assert abs(f0 - 39.25) < 1e-4


def test_renewable_priority_and_hydrogen_storage_reduce_diesel_consumption():
    """验证风-光-氢-储协同在保障孤岛安全前提下显著提升新能源消纳并削减柴油消耗。"""
    full_case = default_case()
    horizon = Horizon(name=HorizonName.daily, steps=48, interval_minutes=60)
    settings = SolverSettings(name="highs", mip_gap=0.02)
    full_res = PlanRunner(full_case, horizon, solver_name="highs", solver_settings=settings).run(start_hour=0.0)
    assert full_res.status == "solved"
    assert full_res.security_report.passed is True
    assert full_res.energy_metrics.lost_load_kwh == 0.0
    assert full_res.energy_metrics.renewable_utilization_pct >= 98.0
    assert full_res.energy_metrics.hydrogen_produced_kg > 20.0

    # 对比组：关闭氢能系统与电化学储能，仅靠风光+柴油机孤岛供电
    no_h2_bat = full_case.model_copy(update={"hydrogen_systems": [], "batteries": []})
    base_res = PlanRunner(no_h2_bat, horizon, solver_name="highs", solver_settings=settings).run(start_hour=0.0)
    assert base_res.status == "solved"
    assert full_res.fuel_summary.total_liters < base_res.fuel_summary.total_liters * 0.2
    assert full_res.energy_metrics.renewable_utilization_pct > base_res.energy_metrics.renewable_utilization_pct + 20.0

    # 验证全时段不存在电解槽与燃料电池同时运行的环流
    for row in full_res.dispatch:
        for h_row in row["hydrogen"].values():
            assert not (h_row["electrolyzer_kw"] > 1e-3 and h_row["fuel_cell_kw"] > 1e-3)


def test_symmetric_fleet_aggregation_and_disaggregation_security():
    """验证 4 台同型柴发 + 6 组同型电池无损聚合求解与个体拆解后 100% 通过安全校核。"""
    base = default_case()
    g0 = base.generators[0].model_copy(update={"initial_on": False, "initial_power_kw": 0.0})
    b0 = base.batteries[0]
    sym_gens = [g0.model_copy(update={"id": f"dg_{i}", "name": f"柴发{i}"}) for i in range(4)]
    sym_bats = [b0.model_copy(update={"id": f"bat_{i}", "name": f"储能{i}", "capacity_kwh": 60.0, "max_charge_kw": 60.0, "max_discharge_kw": 60.0}) for i in range(6)]
    sym_case = base.model_copy(update={"generators": sym_gens, "batteries": sym_bats})
    horizon = Horizon(name=HorizonName.daily, steps=24, interval_minutes=60)
    res = PlanRunner(sym_case, horizon, solver_name="highs", solver_settings=SolverSettings(name="highs", time_limit_seconds=15, mip_gap=0.02)).run()
    assert res.status == "solved"
    assert res.security_report.passed is True
    assert len(res.dispatch) == 24
    assert set(res.dispatch[0]["generators"].keys()) == {f"dg_{i}" for i in range(4)}
    assert set(res.dispatch[0]["batteries"].keys()) == {f"bat_{i}" for i in range(6)}


def test_empty_dispatch_fails_security_and_detects_battery_simultaneous_flow():
    """验证空结果必须判安全失败，且独立校核器能够捕获电池同时充放环流。"""
    from common.coordination import verify_plan_security

    case = default_case()
    empty_rep = verify_plan_security(case, [])
    assert empty_rep.passed is False
    assert empty_rep.violations

    bad_row = {
        "step": 0,
        "demand_kw": 100.0,
        "generators": {g.id: {"power_kw": 0.0, "on": 0, "fuel_lph": 0.0} for g in case.generators},
        "renewables": {r.id: 100.0 if i == 0 else 0.0 for i, r in enumerate(case.renewables)},
        "batteries": {
            b.id: {"charge_kw": 20.0, "discharge_kw": 20.0, "soc_kwh": b.initial_soc * b.capacity_kwh, "soc_pct": b.initial_soc * 100.0}
            for b in case.batteries
        },
        "hydrogen": {h.id: {"electrolyzer_kw": 0.0, "fuel_cell_kw": 0.0, "level_kg": h.tank.initial_level_fraction * h.tank.capacity_kg} for h in case.hydrogen_systems},
        "flexible_loads": {f.id: 0.0 for f in case.flexible_loads},
        "grid_import_kw": 0.0,
        "grid_export_kw": 0.0,
        "lost_load_kw": 0.0,
        "reserve_kw": 500.0,
        "reserve_required_kw": 50.0,
    }
    ring_rep = verify_plan_security(case, [bad_row], interval_minutes=60)
    assert ring_rep.passed is False
    assert any("同时充放电环流" in v for v in ring_rep.violations)
