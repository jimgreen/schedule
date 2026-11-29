from __future__ import annotations

import math
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


H2_LHV_KWH_PER_KG = 33.33


class FuelCurvePoint(BaseModel):
    """柴油发电机组分段线性油耗曲线采样点。"""

    model_config = ConfigDict(extra="forbid")
    power_kw: float = Field(gt=0, description="发电有功出力 (kW)")
    liters_per_hour: float = Field(gt=0, description="对应小时油耗率 (L/h)")


class DieselGenerator(BaseModel):
    """极地柴油发电机组技术与经济参数。"""

    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    fuel_type: Literal["diesel"] = "diesel"
    min_power_kw: float = Field(ge=0)
    max_power_kw: float = Field(gt=0)
    # 兼容既有按步爬坡字段，同时支持按物理小时爬坡速率自动适配多时间尺度
    ramp_up_kw_per_step: float = Field(default=180.0, gt=0)
    ramp_down_kw_per_step: float = Field(default=180.0, gt=0)
    ramp_up_kw_per_hour: float | None = Field(default=None, gt=0)
    ramp_down_kw_per_hour: float | None = Field(default=None, gt=0)
    min_up_steps: int = Field(default=2, ge=1)
    min_down_steps: int = Field(default=2, ge=1)
    min_up_minutes: int | None = Field(default=None, ge=15)
    min_down_minutes: int | None = Field(default=None, ge=15)
    startup_cost: float = Field(default=25.0, ge=0)
    shutdown_cost: float = Field(default=8.0, ge=0)
    fuel_price_per_liter: float = Field(default=12.5, ge=0)
    fuel_curve: list[FuelCurvePoint] = Field(min_length=2)
    grid_forming: bool = True
    initial_on: bool = False
    initial_power_kw: float = Field(default=0.0, ge=0)
    initial_up_steps: int = Field(default=0, ge=0)
    initial_down_steps: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_curve(self) -> "DieselGenerator":
        if self.min_power_kw > self.max_power_kw:
            raise ValueError("min_power_kw 必须小于等于 max_power_kw")
        powers = [point.power_kw for point in self.fuel_curve]
        if powers != sorted(set(powers)):
            raise ValueError("油耗曲线出力采样点必须严格递增")
        if powers[0] > self.min_power_kw or powers[-1] < self.max_power_kw:
            raise ValueError("油耗曲线范围必须完整覆盖机组最小至最大出力区间")
        return self

    def effective_ramp_up(self, step_hours: float) -> float:
        """按当前调度时间步长换算单步最大上爬坡能力 (kW/step)。"""
        rate_per_hour = self.ramp_up_kw_per_hour if self.ramp_up_kw_per_hour is not None else self.ramp_up_kw_per_step
        return max(1e-3, rate_per_hour * step_hours)

    def effective_ramp_down(self, step_hours: float) -> float:
        """按当前调度时间步长换算单步最大下爬坡能力 (kW/step)。"""
        rate_per_hour = self.ramp_down_kw_per_hour if self.ramp_down_kw_per_hour is not None else self.ramp_down_kw_per_step
        return max(1e-3, rate_per_hour * step_hours)

    def effective_min_up_steps(self, interval_minutes: int) -> int:
        """按时间步长换算最小连续开机步数。"""
        if self.min_up_minutes is not None:
            return max(1, math.ceil(self.min_up_minutes / interval_minutes))
        return self.min_up_steps

    def effective_min_down_steps(self, interval_minutes: int) -> int:
        """按时间步长换算最小连续停机步数。"""
        if self.min_down_minutes is not None:
            return max(1, math.ceil(self.min_down_minutes / interval_minutes))
        return self.min_down_steps


class Renewable(BaseModel):
    """风电或光伏新能源发电单元。"""

    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    kind: Literal["wind", "pv"]
    capacity_kw: float = Field(gt=0)
    curtailment_cost_per_kwh: float = Field(default=0.65, ge=0)
    forecast_uncertainty_fraction: float = Field(default=0.12, ge=0, le=0.5)


class Battery(BaseModel):
    """电化学储能系统（支持构网型 VSG 与能量受限旋转备用）。"""

    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    capacity_kwh: float = Field(gt=0)
    max_charge_kw: float = Field(gt=0)
    max_discharge_kw: float = Field(gt=0)
    charge_efficiency: float = Field(gt=0, le=1)
    discharge_efficiency: float = Field(gt=0, le=1)
    min_soc: float = Field(ge=0, le=1)
    max_soc: float = Field(gt=0, le=1)
    initial_soc: float = Field(ge=0, le=1)
    terminal_soc: float | None = Field(default=None, ge=0, le=1)
    degradation_cost_per_kwh: float = Field(default=0.04, ge=0)
    grid_forming: bool = True
    reserve_duration_hours: float = Field(default=0.5, gt=0)
    max_daily_cycles: float = Field(default=2.0, gt=0, le=50)

    @model_validator(mode="after")
    def validate_soc(self) -> "Battery":
        if self.min_soc > self.max_soc or not self.min_soc <= self.initial_soc <= self.max_soc:
            raise ValueError("储能 SOC 参数必须满足 min_soc <= initial_soc <= max_soc")
        return self


class Electrolyzer(BaseModel):
    """电解水制氢装置（优先消纳富余绿电转化为氢气）。"""

    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    min_power_kw: float = Field(default=15.0, ge=0)
    max_power_kw: float = Field(gt=0)
    kwh_per_kg_h2: float = Field(default=52.0, gt=0)
    efficiency: float | None = Field(default=None, gt=0.05, le=1.0)
    min_up_hours: float = Field(default=1.0, ge=0.0, le=24.0)
    ramp_up_kw_per_hour: float = Field(default=360.0, gt=0)
    ramp_down_kw_per_hour: float = Field(default=360.0, gt=0)
    startup_cost: float = Field(default=3.0, ge=0)
    om_cost_per_kwh: float = Field(default=0.015, ge=0)
    initial_on: bool = False
    initial_power_kw: float = Field(default=0.0, ge=0)

    @model_validator(mode="after")
    def validate_bounds(self) -> "Electrolyzer":
        if self.min_power_kw > self.max_power_kw:
            raise ValueError("电解槽 min_power_kw 必须小于等于 max_power_kw")
        if self.efficiency is None:
            self.efficiency = round(min(1.0, max(0.05, H2_LHV_KWH_PER_KG / self.kwh_per_kg_h2)), 4)
        else:
            expected_kwh = H2_LHV_KWH_PER_KG / self.efficiency
            if abs(expected_kwh - self.kwh_per_kg_h2) > 0.2:
                self.kwh_per_kg_h2 = round(expected_kwh, 3)
        return self

    def effective_min_up_steps(self, interval_minutes: int) -> int:
        """按时间步长换算最小连续开机步数。"""
        if self.min_up_hours <= 1e-6:
            return 1
        return max(1, math.ceil(self.min_up_hours * 60.0 / interval_minutes))


class HydrogenTank(BaseModel):
    """长时储氢罐系统（跨日/跨周极地能量缓冲核心）。"""

    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    capacity_kg: float = Field(gt=0)
    min_level_fraction: float = Field(default=0.10, ge=0, le=1)
    max_level_fraction: float = Field(default=0.95, gt=0, le=1)
    initial_level_fraction: float = Field(default=0.45, ge=0, le=1)
    terminal_level_fraction: float | None = Field(default=None, ge=0, le=1)
    self_discharge_per_hour: float = Field(default=0.0, ge=0, le=0.05)

    @model_validator(mode="after")
    def validate_levels(self) -> "HydrogenTank":
        if self.min_level_fraction > self.max_level_fraction:
            raise ValueError("储氢罐 min_level_fraction 必须小于等于 max_level_fraction")
        if not self.min_level_fraction <= self.initial_level_fraction <= self.max_level_fraction:
            raise ValueError("储氢罐初始储氢比例必须在安全上下限之间")
        return self


class FuelCell(BaseModel):
    """氢燃料电池发电装置（绿氢发电替代柴油机）。"""

    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    min_power_kw: float = Field(default=10.0, ge=0)
    max_power_kw: float = Field(gt=0)
    kg_h2_per_kwh: float = Field(default=0.060, gt=0)
    efficiency: float | None = Field(default=None, gt=0.05, le=1.0)
    min_up_hours: float = Field(default=1.0, ge=0.0, le=24.0)
    ramp_up_kw_per_hour: float = Field(default=240.0, gt=0)
    ramp_down_kw_per_hour: float = Field(default=240.0, gt=0)
    startup_cost: float = Field(default=4.0, ge=0)
    om_cost_per_kwh: float = Field(default=0.025, ge=0)
    grid_forming: bool = False
    initial_on: bool = False
    initial_power_kw: float = Field(default=0.0, ge=0)

    @model_validator(mode="after")
    def validate_bounds(self) -> "FuelCell":
        if self.min_power_kw > self.max_power_kw:
            raise ValueError("燃料电池 min_power_kw 必须小于等于 max_power_kw")
        if self.efficiency is None:
            self.efficiency = round(min(1.0, max(0.05, 1.0 / (self.kg_h2_per_kwh * H2_LHV_KWH_PER_KG))), 4)
        else:
            expected_kg = 1.0 / (self.efficiency * H2_LHV_KWH_PER_KG)
            if abs(expected_kg - self.kg_h2_per_kwh) > 0.0005:
                self.kg_h2_per_kwh = round(expected_kg, 5)
        return self

    def effective_min_up_steps(self, interval_minutes: int) -> int:
        """按时间步长换算最小连续开机步数。"""
        if self.min_up_hours <= 1e-6:
            return 1
        return max(1, math.ceil(self.min_up_hours * 60.0 / interval_minutes))


class HydrogenSystem(BaseModel):
    """电-氢-电耦合氢能子系统。"""

    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    electrolyzer: Electrolyzer
    tank: HydrogenTank
    fuel_cell: FuelCell
    allow_simultaneous_operation: bool = False


class FlexibleLoad(BaseModel):
    """分级柔性/可平移/可削减负荷。"""

    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    category: Literal["shiftable", "thermal_flexible", "curtailable"] = "shiftable"
    priority: Literal["critical", "flexible", "deferrable"] = "deferrable"
    min_kw: float = Field(ge=0)
    max_kw: float = Field(gt=0)
    nominal_kw: float | None = Field(default=None, ge=0)
    shiftable_energy_kwh: float = Field(default=0.0, ge=0)
    energy_tolerance_fraction: float = Field(default=0.0, ge=0, le=0.5)
    adjustment_cost_per_kwh: float = Field(default=0.04, ge=0)

    @model_validator(mode="after")
    def validate_bounds(self) -> "FlexibleLoad":
        if self.min_kw > self.max_kw:
            raise ValueError("可调负荷 min_kw 必须小于等于 max_kw")
        return self


class GridConnection(BaseModel):
    """外部联络线配置（南极秦岭站默认孤岛运行 islanded=True）。"""

    model_config = ConfigDict(extra="forbid")
    islanded: bool = True
    import_limit_kw: float = Field(default=0.0, ge=0)
    export_limit_kw: float = Field(default=0.0, ge=0)
    import_price_per_kwh: float = Field(default=0.9, ge=0)
    export_price_per_kwh: float = Field(default=0.25, ge=0)


class GridSecurityConfig(BaseModel):
    """高比例新能源孤岛微电网安全与优先消纳策略参数。"""

    model_config = ConfigDict(extra="forbid")
    load_reserve_fraction: float = Field(default=0.10, ge=0, le=0.5)
    wind_reserve_fraction: float = Field(default=0.15, ge=0, le=0.5)
    pv_reserve_fraction: float = Field(default=0.10, ge=0, le=0.5)
    min_grid_forming_ratio: float = Field(default=0.35, ge=0, le=1.0)
    min_grid_forming_kw: float = Field(default=80.0, ge=0)
    max_renewable_penetration: float = Field(default=1.0, gt=0, le=1.0)
    max_lost_load_fraction: float = Field(default=0.25, ge=0, le=1.0)
    renewable_curtailment_penalty: float = Field(default=0.65, ge=0)
    lost_load_penalty: float = Field(default=20000.0, ge=0)
    diesel_carbon_kg_per_liter: float = Field(default=2.68, ge=0)
    baseline_diesel_l_per_kwh: float = Field(default=0.28, gt=0)


class HorizonName(str, Enum):
    weekly = "weekly"
    daily = "daily"
    hourly = "hourly"


class Horizon(BaseModel):
    """调度时间尺度配置。"""

    name: HorizonName
    steps: int = Field(gt=0)
    interval_minutes: int = Field(gt=0)
    execute_steps: int = Field(default=0, ge=0)

    @classmethod
    def weekly(cls) -> "Horizon":
        return cls(name=HorizonName.weekly, steps=168, interval_minutes=60)

    @classmethod
    def daily(cls) -> "Horizon":
        return cls(name=HorizonName.daily, steps=96, interval_minutes=15)

    @classmethod
    def hourly(cls) -> "Horizon":
        return cls(name=HorizonName.hourly, steps=16, interval_minutes=15, execute_steps=1)

    @property
    def step_hours(self) -> float:
        return self.interval_minutes / 60.0


class Forecast(BaseModel):
    """风光荷预测序列（基准为小时级序列，可按需要重采样到 15 分钟）。"""

    model_config = ConfigDict(extra="forbid")
    demand_kw: list[float] = Field(min_length=1)
    wind_kw: list[float] = Field(min_length=1)
    pv_kw: list[float] = Field(min_length=1)
    reserve_fraction: float = Field(default=0.10, ge=0, le=1)

    @model_validator(mode="after")
    def validate_lengths(self) -> "Forecast":
        lengths = {len(self.demand_kw), len(self.wind_kw), len(self.pv_kw)}
        if len(lengths) != 1:
            raise ValueError("负荷、风电、光伏预测序列长度必须一致")
        if any(value < 0 for values in (self.demand_kw, self.wind_kw, self.pv_kw) for value in values):
            raise ValueError("预测功率值不能为负数")
        return self


class RuntimeState(BaseModel):
    """跨层级衔接及日内滚动调度的实时设备状态快照。"""

    model_config = ConfigDict(extra="forbid")
    step_index: int = Field(default=0, ge=0)
    generator_on: dict[str, bool] = Field(default_factory=dict)
    generator_power_kw: dict[str, float] = Field(default_factory=dict)
    generator_up_steps: dict[str, int] = Field(default_factory=dict)
    generator_down_steps: dict[str, int] = Field(default_factory=dict)
    battery_soc: dict[str, float] = Field(default_factory=dict)
    hydrogen_level_kg: dict[str, float] = Field(default_factory=dict)
    electrolyzer_on: dict[str, bool] = Field(default_factory=dict)
    electrolyzer_power_kw: dict[str, float] = Field(default_factory=dict)
    electrolyzer_up_steps: dict[str, int] = Field(default_factory=dict)
    fuel_cell_on: dict[str, bool] = Field(default_factory=dict)
    fuel_cell_power_kw: dict[str, float] = Field(default_factory=dict)
    fuel_cell_up_steps: dict[str, int] = Field(default_factory=dict)


class CoordinationGuidance(BaseModel):
    """上级调度向下级调度传递的引导轨迹与软约束目标。"""

    model_config = ConfigDict(extra="forbid")
    source_plan_id: str | None = None
    source_kind: HorizonName | None = None
    window_start_step: int = Field(default=0, ge=0)
    generator_baseline_kw: dict[str, list[float]] = Field(default_factory=dict)
    battery_soc_trajectory: dict[str, list[float]] = Field(default_factory=dict)
    battery_power_baseline_kw: dict[str, list[float]] = Field(default_factory=dict)
    hydrogen_level_trajectory: dict[str, list[float]] = Field(default_factory=dict)
    battery_terminal_soc: dict[str, float] = Field(default_factory=dict)
    hydrogen_terminal_kg: dict[str, float] = Field(default_factory=dict)
    battery_remaining_cycles: dict[str, float] = Field(default_factory=dict)
    battery_soc_weight: float = Field(default=5.0, ge=0)
    battery_trajectory_weight: float = Field(default=1.2, ge=0)
    battery_power_deviation_weight: float = Field(default=0.12, ge=0)
    hydrogen_level_weight: float = Field(default=72.0, ge=0)
    generator_deviation_weight: float = Field(default=0.25, ge=0)


class CaseData(BaseModel):
    """南极秦岭站微电网完整调度算例配置。"""

    model_config = ConfigDict(extra="forbid")
    station_name: str = "南极秦岭站微电网"
    generators: list[DieselGenerator] = Field(min_length=1)
    renewables: list[Renewable] = Field(default_factory=list)
    batteries: list[Battery] = Field(default_factory=list)
    hydrogen_systems: list[HydrogenSystem] = Field(default_factory=list)
    flexible_loads: list[FlexibleLoad] = Field(default_factory=list)
    grid: GridConnection = Field(default_factory=GridConnection)
    security: GridSecurityConfig = Field(default_factory=GridSecurityConfig)
    forecast: Forecast
    fuel_price_per_liter: float = Field(default=12.5, ge=0)

    @property
    def horizons(self) -> dict[str, Horizon]:
        return {
            "weekly": Horizon.weekly(),
            "daily": Horizon.daily(),
            "hourly": Horizon.hourly(),
        }

    def forecast_for(
        self,
        horizon: Horizon,
        start_hour: float = 0.0,
        override: dict[str, list[float]] | None = None,
    ) -> dict[str, list[float]]:
        """生成指定时间尺度与起始偏移的确定性风光荷预测序列。"""
        if override is not None:
            for key in ("demand_kw", "wind_kw", "pv_kw"):
                if key not in override or len(override[key]) != horizon.steps:
                    raise ValueError(f"forecast override 缺少字段 {key} 或长度不等于 {horizon.steps}")
            return {key: [max(0.0, float(v)) for v in override[key]] for key in ("demand_kw", "wind_kw", "pv_kw")}

        source = self.forecast
        max_idx = len(source.demand_kw) - 1
        if horizon.interval_minutes == 60 and abs(start_hour - round(start_hour)) < 1e-9:
            offset = int(round(start_hour))
            indices = [min(max(0, offset + i), max_idx) for i in range(horizon.steps)]
            return {key: [float(getattr(source, key)[i]) for i in indices] for key in ("demand_kw", "wind_kw", "pv_kw")}

        import numpy as np

        source_x = np.arange(len(source.demand_kw), dtype=float)
        target_x = start_hour + np.arange(horizon.steps, dtype=float) * horizon.step_hours
        target_x = np.clip(target_x, 0.0, float(max_idx))
        return {
            key: np.interp(target_x, source_x, np.asarray(getattr(source, key), dtype=float)).tolist()
            for key in ("demand_kw", "wind_kw", "pv_kw")
        }


class SolverSettings(BaseModel):
    name: str = "highs"
    time_limit_seconds: float = Field(default=30.0, gt=0)
    mip_gap: float = Field(default=0.01, ge=0, lt=1)
    require_milp: bool = True


class PlanRequest(BaseModel):
    solver: str = "highs"
    time_limit_seconds: float | None = Field(default=None, gt=0)
    mip_gap: float | None = Field(default=None, ge=0, lt=1)
    parent_plan_id: str | None = None
    day_index: int = Field(default=0, ge=0, le=6)
    start_step: int = Field(default=0, ge=0)
    use_runtime_state: bool = False
    runtime_state: RuntimeState | None = None
    forecast_override: dict[str, list[float]] | None = None


class RollingSimRequest(BaseModel):
    """日内多步滚动闭环仿真请求。"""

    solver: str = "highs"
    time_limit_seconds: float | None = Field(default=15.0, gt=0)
    mip_gap: float | None = Field(default=0.01, ge=0, lt=1)
    parent_plan_id: str | None = None
    start_step: int = Field(default=0, ge=0)
    rolling_steps: int = Field(default=8, ge=1, le=96)
    wind_perturbation_pct: float = Field(default=0.0, ge=-0.5, le=0.5)
    pv_perturbation_pct: float = Field(default=0.0, ge=-0.5, le=0.5)
    demand_perturbation_pct: float = Field(default=0.0, ge=-0.3, le=0.3)


class SolveReport(BaseModel):
    solver: str
    status: str
    termination: str
    objective: float | None = None
    mip_gap: float | None = None
    elapsed_seconds: float
    message: str = ""


class FuelSummary(BaseModel):
    total_liters: float
    interval_liters: list[float]
    by_generator_liters: dict[str, float]
    cumulative_liters: list[float]


class EnergyMetrics(BaseModel):
    """高比例新能源微电网消纳、氢储协同、减柴与运行成本核心绩效指标。"""

    total_demand_kwh: float = 0.0
    total_flexible_load_kwh: float = 0.0
    total_load_kwh: float = 0.0
    total_renewable_available_kwh: float = 0.0
    total_renewable_used_kwh: float = 0.0
    wind_generation_kwh: float = 0.0
    pv_generation_kwh: float = 0.0
    total_renewable_curtailed_kwh: float = 0.0
    renewable_penetration_pct: float = 0.0
    renewable_utilization_pct: float = 0.0
    curtailment_rate_pct: float = 0.0
    diesel_generation_kwh: float = 0.0
    diesel_liters: float = 0.0
    estimated_diesel_saved_liters: float = 0.0
    carbon_emission_kg: float = 0.0
    carbon_reduced_kg: float = 0.0
    battery_charge_kwh: float = 0.0
    battery_discharge_kwh: float = 0.0
    electrolyzer_input_kwh: float = 0.0
    hydrogen_produced_kg: float = 0.0
    hydrogen_consumed_kg: float = 0.0
    fuel_cell_generation_kwh: float = 0.0
    lost_load_kwh: float = 0.0
    min_reserve_margin_kw: float = 0.0
    zero_diesel_steps: int = 0
    zero_diesel_ratio_pct: float = 0.0
    fuel_cost_cny: float = 0.0
    startup_shutdown_cost_cny: float = 0.0
    storage_om_cost_cny: float = 0.0
    curtailment_cost_cny: float = 0.0
    operating_cost_cny: float = 0.0


class SecurityCheckReport(BaseModel):
    """后验电网安全与设备能力校核报告。"""

    passed: bool = True
    violations: list[str] = Field(default_factory=list)
    max_power_imbalance_kw: float = 0.0
    min_reserve_slack_kw: float = 0.0
    min_grid_forming_slack_kw: float = 0.0
    max_lost_load_kw: float = 0.0


class PlanResult(BaseModel):
    plan_id: str
    kind: HorizonName
    horizon_steps: int
    interval_minutes: int
    status: str
    parent_plan_id: str | None = None
    window_start_step: int = 0
    dispatch: list[dict[str, Any]]
    executed_dispatch: list[dict[str, Any]]
    fuel_summary: FuelSummary
    energy_metrics: EnergyMetrics = Field(default_factory=EnergyMetrics)
    security_report: SecurityCheckReport = Field(default_factory=SecurityCheckReport)
    terminal_state: RuntimeState | None = None
    solver_report: SolveReport
    created_at: str


class RollingSimulationResult(BaseModel):
    simulation_id: str
    parent_plan_id: str | None = None
    rolling_steps: int
    interval_minutes: int
    step_plans: list[str]
    executed_trajectory: list[dict[str, Any]]
    fuel_summary: FuelSummary
    energy_metrics: EnergyMetrics
    final_state: RuntimeState
    created_at: str


class ControlState(BaseModel):
    auto_hourly_enabled: bool = True
    last_published_plan_id: str | None = None
    last_executed_plan_id: str | None = None
    active_weekly_plan_id: str | None = None
    active_daily_plan_id: str | None = None


class ControlEvent(BaseModel):
    action: str
    plan_id: str | None = None
    detail: str = ""
    created_at: str


class ModuleName(str, Enum):
    """三大调度业务模块枚举。"""

    weekly = "weekly"
    daily = "daily"
    intraday = "intraday"


class WeeklyAlgoParams(BaseModel):
    """周前调度（168×60min）专属算法与建模开关参数。"""

    model_config = ConfigDict(extra="forbid")
    solver: str = "highs"
    time_limit_seconds: float = Field(default=30.0, gt=0)
    mip_gap: float = Field(default=0.015, ge=0, lt=1)
    enable_hydrogen: bool = True
    enable_battery: bool = True
    enable_flexible_loads: bool = True
    terminal_h2_fraction: float = Field(default=0.42, ge=0.05, le=0.95)
    terminal_soc_fraction: float = Field(default=0.50, ge=0.10, le=0.95)
    terminal_h2_weight: float = Field(default=72.0, ge=0)
    curtailment_penalty: float = Field(default=0.70, ge=0)
    weekly_diesel_budget_liters: float = Field(default=1200.0, ge=0)


class DailyAlgoParams(BaseModel):
    """日前调度（96×15min）专属算法、周前衔接与安全备用参数。"""

    model_config = ConfigDict(extra="forbid")
    solver: str = "highs"
    time_limit_seconds: float = Field(default=30.0, gt=0)
    mip_gap: float = Field(default=0.015, ge=0, lt=1)
    day_index: int = Field(default=0, ge=0, le=6)
    use_weekly_guidance: bool = True
    parent_mode_id: str | None = None
    enable_hydrogen: bool = True
    enable_battery: bool = True
    enable_flexible_loads: bool = True
    guidance_h2_weight: float = Field(default=72.0, ge=0)
    guidance_soc_weight: float = Field(default=5.0, ge=0)
    guidance_soc_traj_weight: float = Field(default=1.2, ge=0)
    load_reserve_fraction: float = Field(default=0.10, ge=0, le=0.5)
    wind_reserve_fraction: float = Field(default=0.14, ge=0, le=0.5)
    pv_reserve_fraction: float = Field(default=0.10, ge=0, le=0.5)
    min_grid_forming_ratio: float = Field(default=0.35, ge=0, le=1.0)
    curtailment_penalty: float = Field(default=0.70, ge=0)


class IntradayAlgoParams(BaseModel):
    """日内滚动（16×15min → 执行首步）专属滚动控制与扰动参数。"""

    model_config = ConfigDict(extra="forbid")
    solver: str = "highs"
    time_limit_seconds: float = Field(default=20.0, gt=0)
    mip_gap: float = Field(default=0.015, ge=0, lt=1)
    start_step: int = Field(default=0, ge=0, le=95)
    execution_mode: Literal["single", "rolling_sim"] = "single"
    rolling_steps: int = Field(default=8, ge=1, le=32)
    use_daily_guidance: bool = True
    parent_mode_id: str | None = None
    enable_hydrogen: bool = True
    enable_battery: bool = True
    enable_flexible_loads: bool = True
    baseline_deviation_weight: float = Field(default=0.30, ge=0)
    guidance_soc_traj_weight: float = Field(default=1.5, ge=0)
    wind_perturbation_pct: float = Field(default=0.0, ge=-0.5, le=0.5)
    pv_perturbation_pct: float = Field(default=0.0, ge=-0.5, le=0.5)
    demand_perturbation_pct: float = Field(default=0.0, ge=-0.3, le=0.3)
    curtailment_penalty: float = Field(default=0.70, ge=0)


class ModuleModeConfig(BaseModel):
    """单个模块下独立隔离的计算模式（独享完整设备模型、输入曲线与算法参数）。"""

    model_config = ConfigDict(extra="forbid")
    module: ModuleName
    mode_id: str
    name: str
    description: str = ""
    case_data: CaseData
    input_forecast: dict[str, list[float]]
    runtime_state: RuntimeState | None = None
    algo_params: dict[str, Any] = Field(default_factory=dict)
    updated_at: str = ""


class ModuleModeCreateRequest(BaseModel):
    mode_id: str = Field(min_length=1, max_length=48)
    name: str = Field(min_length=1, max_length=80)
    description: str = ""
    clone_from_mode_id: str | None = None


class ModuleModeUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    case_data: CaseData | None = None
    input_forecast: dict[str, list[float]] | None = None
    runtime_state: RuntimeState | None = None
    algo_params: dict[str, Any] | None = None


class ModuleRunRecord(BaseModel):
    """某计算模式的一次完整运行输出结果快照。"""

    run_id: str
    module: ModuleName
    mode_id: str
    mode_name: str
    status: str
    solver: str
    objective: float | None = None
    mip_gap: float | None = None
    elapsed_seconds: float = 0.0
    horizon_steps: int
    interval_minutes: int
    dispatch: list[dict[str, Any]] = Field(default_factory=list)
    executed_dispatch: list[dict[str, Any]] = Field(default_factory=list)
    fuel_summary: FuelSummary
    energy_metrics: EnergyMetrics
    security_report: SecurityCheckReport
    terminal_state: RuntimeState | None = None
    parent_run_id: str | None = None
    parent_module: str | None = None
    coordination_metrics: dict[str, Any] = Field(default_factory=dict)
    algo_params_snapshot: dict[str, Any] = Field(default_factory=dict)
    created_at: str


class ModuleLogEntry(BaseModel):
    """模块级独立运行日志记录。"""

    id: int = 0
    module: ModuleName
    mode_id: str | None = None
    run_id: str | None = None
    level: Literal["INFO", "WARN", "ERROR"] = "INFO"
    event: str
    message: str
    created_at: str


class ModuleControlState(BaseModel):
    """单调度模块（周前 / 日前 / 日内）独立运行控制与发布状态。"""

    module: ModuleName
    auto_enabled: bool = True
    active_mode_id: str | None = None
    published_run_id: str | None = None
    last_executed_run_id: str | None = None
    updated_at: str = ""


class ModeCompareRequest(BaseModel):
    mode_ids: list[str] = Field(default_factory=list)
    baseline_mode_id: str | None = None


class BatchRunRequest(BaseModel):
    mode_ids: list[str] = Field(default_factory=list)
