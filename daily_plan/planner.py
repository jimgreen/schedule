from __future__ import annotations

from common.coordination import extract_daily_guidance, extract_intraday_guidance
from common.plan_runner import PlanRunner
from common.schemas import CaseData, CoordinationGuidance, Horizon, PlanResult, RuntimeState, SolverSettings


class DailyPlanner(PlanRunner):
    """南极秦岭站日前调度器（96 × 15 min）。

    自动承接周前调度的跨日储氢、日末 SOC 与柴发基线引导，生成次日 96 点精细化计划。
    """

    def __init__(
        self,
        case: CaseData,
        solver_name: str = "highs",
        solver=None,
        solver_settings: SolverSettings | None = None,
    ):
        super().__init__(case, Horizon.daily(), solver_name=solver_name, solver=solver, solver_settings=solver_settings)

    def run_with_weekly(
        self,
        weekly_plan: PlanResult | None = None,
        day_index: int = 0,
        runtime_state: RuntimeState | None = None,
        forecast_override: dict[str, list[float]] | None = None,
    ) -> PlanResult:
        """衔接周前计划并求解第 day_index 天的 96×15min 日前调度。"""
        guidance: CoordinationGuidance | None = None
        derived_state: RuntimeState | None = None
        if weekly_plan is not None:
            guidance, derived_state = extract_daily_guidance(weekly_plan, self.case, day_index=day_index)
        effective_state = runtime_state or derived_state
        return self.run(
            guidance=guidance,
            runtime_state=effective_state,
            start_hour=float(day_index * 24),
            window_start_step=day_index * 96,
            forecast_override=forecast_override,
        )

    def guidance_for_intraday(
        self,
        daily_plan: PlanResult,
        start_step: int = 0,
        horizon_steps: int = 16,
    ) -> CoordinationGuidance:
        """从日前计划中提取日内滚动窗口的参考轨迹与窗末储氢/SOC 目标。"""
        return extract_intraday_guidance(daily_plan, self.case, start_step=start_step, horizon_steps=horizon_steps)
