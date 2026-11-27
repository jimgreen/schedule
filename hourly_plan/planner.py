from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from common.coordination import extract_intraday_guidance, initial_runtime_state, state_from_dispatch_row
from common.plan_runner import PlanRunner, compute_energy_metrics
from common.schemas import (
    CaseData,
    CoordinationGuidance,
    FuelSummary,
    Horizon,
    PlanResult,
    RollingSimulationResult,
    RuntimeState,
    SolverSettings,
)


class HourlyPlanner(PlanRunner):
    """南极秦岭站日内滚动调度器（未来 16 × 15 min 滚动窗口，仅执行当前首步 15 min）。

    支持单步滚动重算与多步连续闭环仿真，每步动态衔接日前引导轨迹与最新实时设备状态。
    """

    def __init__(
        self,
        case: CaseData,
        solver_name: str = "highs",
        solver=None,
        solver_settings: SolverSettings | None = None,
    ):
        super().__init__(case, Horizon.hourly(), solver_name=solver_name, solver=solver, solver_settings=solver_settings)

    def run_step(
        self,
        daily_plan: PlanResult | None = None,
        start_step: int = 0,
        runtime_state: RuntimeState | None = None,
        forecast_override: dict[str, list[float]] | None = None,
    ) -> PlanResult:
        """执行单次日内滚动优化（16×15min），仅将首步写入 executed_dispatch 并输出更新后状态。"""
        guidance: CoordinationGuidance | None = None
        if daily_plan is not None:
            guidance = extract_intraday_guidance(daily_plan, self.case, start_step=start_step, horizon_steps=self.horizon.steps)
        return self.run(
            guidance=guidance,
            runtime_state=runtime_state,
            start_hour=start_step * self.horizon.step_hours,
            window_start_step=start_step,
            forecast_override=forecast_override,
        )

    def run_rolling_simulation(
        self,
        rolling_steps: int = 8,
        daily_plan: PlanResult | None = None,
        start_step: int = 0,
        initial_state: RuntimeState | None = None,
        wind_perturbation_pct: float = 0.0,
        pv_perturbation_pct: float = 0.0,
        demand_perturbation_pct: float = 0.0,
    ) -> RollingSimulationResult:
        """连续执行多步日内滚动闭环仿真，逐步前推柴发、储能与储氢实时物理状态。"""
        state = initial_state or initial_runtime_state(self.case)
        executed_rows: list[dict[str, Any]] = []
        step_plan_ids: list[str] = []
        interval_liters: list[float] = []
        by_gen_liters = {g.id: 0.0 for g in self.case.generators}
        dt = self.horizon.step_hours

        for offset in range(rolling_steps):
            current_step = start_step + offset
            base_fc = self.case.forecast_for(self.horizon, start_hour=current_step * dt)
            override: dict[str, list[float]] | None = None
            if abs(wind_perturbation_pct) > 1e-9 or abs(pv_perturbation_pct) > 1e-9 or abs(demand_perturbation_pct) > 1e-9:
                # 近端步长施加超短期实测扰动，远端逐步回归日前预测
                override = {"demand_kw": [], "wind_kw": [], "pv_kw": []}
                for k in range(self.horizon.steps):
                    decay = max(0.0, 1.0 - k / float(self.horizon.steps))
                    override["demand_kw"].append(round(max(0.0, base_fc["demand_kw"][k] * (1.0 + demand_perturbation_pct * decay)), 4))
                    override["wind_kw"].append(round(max(0.0, base_fc["wind_kw"][k] * (1.0 + wind_perturbation_pct * decay)), 4))
                    override["pv_kw"].append(round(max(0.0, base_fc["pv_kw"][k] * (1.0 + pv_perturbation_pct * decay)), 4))

            step_res = self.run_step(
                daily_plan=daily_plan,
                start_step=current_step,
                runtime_state=state,
                forecast_override=override,
            )
            step_plan_ids.append(step_res.plan_id)
            if not step_res.executed_dispatch:
                break

            exec_row = dict(step_res.executed_dispatch[0])
            exec_row["step"] = current_step
            executed_rows.append(exec_row)

            step_liters = 0.0
            for gen in self.case.generators:
                liters = float(exec_row.get("generators", {}).get(gen.id, {}).get("fuel_lph", 0.0)) * dt
                by_gen_liters[gen.id] += liters
                step_liters += liters
            interval_liters.append(round(step_liters, 4))

            state = state_from_dispatch_row(exec_row, self.case, previous_state=state, step_index=current_step + 1)

        cumulative: list[float] = []
        running = 0.0
        for liters in interval_liters:
            running += liters
            cumulative.append(round(running, 4))

        fuel_summary = FuelSummary(
            total_liters=round(sum(interval_liters), 4),
            interval_liters=interval_liters,
            by_generator_liters={k: round(v, 4) for k, v in by_gen_liters.items()},
            cumulative_liters=cumulative,
        )
        metrics = compute_energy_metrics(self.case, executed_rows, dt, fuel_summary)
        return RollingSimulationResult(
            simulation_id=f"roll-{uuid.uuid4().hex[:10]}",
            parent_plan_id=daily_plan.plan_id if daily_plan else None,
            rolling_steps=len(executed_rows),
            interval_minutes=self.horizon.interval_minutes,
            step_plans=step_plan_ids,
            executed_trajectory=executed_rows,
            fuel_summary=fuel_summary,
            energy_metrics=metrics,
            final_state=state,
            created_at=datetime.now(timezone.utc).isoformat(),
        )


# 语义别名，便于按“日内滚动调度”命名调用
IntradayRollingPlanner = HourlyPlanner
