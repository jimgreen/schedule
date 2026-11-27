from common.sample_data import default_case
from common.schemas import SolveReport, SolverSettings
from daily_plan.planner import DailyPlanner
from hourly_plan.planner import HourlyPlanner
from weekly_plan.planner import WeeklyPlanner


class FakeSolver:
    def solve(self, model):
        for g in model.G:
            for t in model.T:
                model.unit_on[g, t].value = 1
                model.power[g, t].value = 0
                model.fuel_lph[g, t].value = 0
        for t in model.T:
            model.grid_import[t].value = 0
            model.grid_export[t].value = 0
            model.reserve[t].value = 100
            model.reserve_required[t].value = 20
            model.reserve_shortfall[t].value = 0
            model.lost_load[t].value = 0
        for r in model.R:
            for t in model.T:
                model.renewable_dispatch[r, t].value = 0
                model.renewable_curtailment[r, t].value = model._renewable_available[(r, int(t))]
        for b in model.B:
            for t in model.T:
                model.charge[b, t].value = 0
                model.discharge[b, t].value = 0
                model.soc[b, t].value = 400
                model.battery_reserve[b, t].value = 80
        for h in model.H:
            for t in model.T:
                model.ely_on[h, t].value = 0
                model.ely_power[h, t].value = 0
                model.fc_on[h, t].value = 0
                model.fc_power[h, t].value = 0
                model.h2_level[h, t].value = 50
                model.fc_reserve[h, t].value = 0
        for f in model.F:
            for t in model.T:
                model.flex_power[f, t].value = 20
        return SolveReport(solver="fake", status="ok", termination="optimal", objective=0, elapsed_seconds=0)


def test_planners_use_required_lengths():
    case = default_case()
    assert WeeklyPlanner(case).horizon.steps == 168
    assert DailyPlanner(case).horizon.steps == 96
    assert HourlyPlanner(case).horizon.steps == 16


def test_hourly_plan_only_executes_first_quarter_hour():
    result = HourlyPlanner(default_case(), solver=FakeSolver()).run()
    assert len(result.dispatch) == 16
    assert len(result.executed_dispatch) == 1
    assert result.executed_dispatch[0] == result.dispatch[0]
    assert result.terminal_state is not None
    assert result.terminal_state.step_index == 1


def test_three_tier_cascade_and_rolling_closed_loop():
    """验证周前 -> 日前 -> 日内多步滚动闭环的跨层引导衔接与状态前推。"""
    case = default_case()
    settings = SolverSettings(name="highs", time_limit_seconds=30.0, mip_gap=0.02)

    weekly = WeeklyPlanner(case, solver_name="highs", solver_settings=settings).run()
    assert weekly.status == "solved"
    assert weekly.security_report.passed is True
    assert weekly.energy_metrics.renewable_penetration_pct > 85.0

    daily = DailyPlanner(case, solver_name="highs", solver_settings=settings).run_with_weekly(weekly, day_index=3)
    assert daily.status == "solved"
    assert daily.parent_plan_id == weekly.plan_id
    assert daily.security_report.passed is True

    sim = HourlyPlanner(case, solver_name="highs", solver_settings=settings).run_rolling_simulation(
        rolling_steps=4,
        daily_plan=daily,
        start_step=0,
        wind_perturbation_pct=-0.15,
    )
    assert sim.rolling_steps == 4
    assert len(sim.executed_trajectory) == 4
    assert sim.parent_plan_id == daily.plan_id
    assert sim.final_state.step_index == 4
    assert sim.energy_metrics.lost_load_kwh == 0.0
