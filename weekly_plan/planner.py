from __future__ import annotations

from common.coordination import extract_daily_guidance
from common.plan_runner import PlanRunner
from common.schemas import CaseData, CoordinationGuidance, Horizon, PlanResult, RuntimeState, SolverSettings


class WeeklyPlanner(PlanRunner):
    """南极秦岭站周前调度器（168 × 60 min）。

    统筹跨日极地气象波动，输出周级储氢轨迹、储能日末引导 SOC 及柴发周基线。
    """

    def __init__(
        self,
        case: CaseData,
        solver_name: str = "highs",
        solver=None,
        solver_settings: SolverSettings | None = None,
    ):
        super().__init__(case, Horizon.weekly(), solver_name=solver_name, solver=solver, solver_settings=solver_settings)

    def guidance_for_day(self, weekly_plan: PlanResult, day_index: int = 0) -> tuple[CoordinationGuidance, RuntimeState | None]:
        """从周前计划中提取指定天（0..6）的日前调度引导目标与起始状态。"""
        return extract_daily_guidance(weekly_plan, self.case, day_index=day_index)
