from common.sample_data import default_case
from common.schemas import Horizon, SolverSettings


def test_default_case_matches_qinling_station_resources():
    case = default_case()
    assert "秦岭" in case.station_name
    assert case.grid.islanded is True
    assert case.generators[0].fuel_type == "diesel"
    assert len(case.generators[0].fuel_curve) >= 3
    assert all(p.power_kw < q.power_kw for p, q in zip(case.generators[0].fuel_curve, case.generators[0].fuel_curve[1:]))
    assert {r.kind for r in case.renewables} == {"wind", "pv"}
    assert len(case.batteries) >= 1
    assert len(case.hydrogen_systems) >= 1
    assert len(case.flexible_loads) >= 2


def test_horizon_lengths_and_physical_scaling():
    assert Horizon.weekly().steps == 168
    assert Horizon.daily().steps == 96
    assert Horizon.hourly().steps == 16
    assert Horizon.hourly().execute_steps == 1

    gen = default_case().generators[0]
    assert gen.effective_ramp_up(1.0) == 4.0 * gen.effective_ramp_up(0.25)
    assert gen.effective_min_up_steps(60) == 1
    assert gen.effective_min_up_steps(15) == 4


def test_solver_settings_require_milp():
    settings = SolverSettings(name="highs", mip_gap=0.01)
    assert settings.require_milp is True
