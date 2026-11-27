from __future__ import annotations

import math

from .schemas import (
    Battery,
    CaseData,
    DieselGenerator,
    Electrolyzer,
    FlexibleLoad,
    Forecast,
    FuelCell,
    FuelCurvePoint,
    GridConnection,
    GridSecurityConfig,
    HydrogenSystem,
    HydrogenTank,
    Renewable,
)


def _qinling_demand_profile() -> list[float]:
    """南极秦岭站 168 小时刚性基荷曲线 (kW)。

    包含站区科研实验、生命保障、通信导航及低温伴热等刚性负荷：
    日间科考与站务高峰 ~210 kW，夜间低谷 ~145 kW，叠加周内寒潮低温负荷抬升。
    """
    values: list[float] = []
    for hour in range(168):
        hod = hour % 24
        # 日内双峰特征：上午科研作业 + 傍晚生活采暖峰
        diurnal = 26.0 * math.sin((hod - 7) * math.pi / 12.0) + 12.0 * math.sin((hod - 15) * math.pi / 6.0)
        # 第 4~5 天遭遇寒潮降温，刚性保温负荷略增
        cold_snap = 24.0 * math.exp(-((hour - 108.0) / 18.0) ** 2)
        values.append(round(max(120.0, 172.0 + diurnal + cold_snap), 2))
    return values


def _qinling_wind_profile() -> list[float]:
    """南极罗斯海恩克斯堡岛（秦岭站）168 小时风电可用出力曲线 (kW)。

    恩克斯堡岛以强下降风著称，同时伴随阶段性静风窗口（第 3~4 天低风期，考验氢储长时支撑能力）。
    """
    values: list[float] = []
    for hour in range(168):
        # 第 1~2 天强风富余（利于电解槽制氢蓄能），第 4~5 天静风/弱风，第 6~7 天风力恢复
        synoptic = 135.0 + 75.0 * math.cos((hour - 18.0) * math.pi / 72.0)
        katabatic = 38.0 * math.sin((hour + 3.0) * math.pi / 12.0)
        # 第 96~116 小时深度低风窗口
        calm_dip = -95.0 * math.exp(-((hour - 104.0) / 11.0) ** 2)
        val = max(8.0, min(250.0, synoptic + katabatic + calm_dip))
        values.append(round(val, 2))
    return values


def _qinling_pv_profile() -> list[float]:
    """南极秦岭站南半球夏季高日照 168 小时光伏可用出力曲线 (kW)。

    高纬度极昼期日照时间长（每日有效光照约 18~20 小时），叠加第 4~5 天阴雪云层衰减。
    """
    values: list[float] = []
    for hour in range(168):
        hod = hour % 24
        # 南极夏季高纬度宽日照波峰，午夜仍有低仰角散射光照
        solar_angle = max(0.0, math.sin((hod - 3.5) * math.pi / 19.0))
        base_pv = 22.0 + 225.0 * (solar_angle**1.35)
        # 第 4~5 天暴雪云层遮挡导致光照减半
        blizzard_cloud = 1.0 - 0.58 * math.exp(-((hour - 108.0) / 16.0) ** 2)
        val = max(0.0, min(260.0, base_pv * blizzard_cloud))
        values.append(round(val, 2))
    return values


def qinling_weather_profile(
    steps: int,
    interval_minutes: int,
    start_hour: float = 0.0,
    wind_kw: list[float] | None = None,
    pv_kw: list[float] | None = None,
) -> dict:
    """生成与南极秦岭站风光荷物理自洽的极地气象场序列与极端窗口标注。

    物理耦合机制：
    1. 恩克斯堡岛下降风速 (m/s) 与风电可用出力三次方/额定特性耦合；
    2. 南极夏季极昼太阳辐照度 (W/m²) 与光伏可用出力耦合（含 D4~D5 暴雪云层衰减）；
    3. 站区环境气温 (°C) 在 D4~D5 寒潮谷底骤降至 -23°C 以下，驱动站区电采暖与保温负荷抬升。
    """
    wind_speed_ms: list[float] = []
    irradiance_wm2: list[float] = []
    temperature_c: list[float] = []
    regimes: list[str] = []

    dt_h = interval_minutes / 60.0
    for idx in range(steps):
        hour = (start_hour + idx * dt_h) % 168.0
        hod = hour % 24.0

        # 风速反演（若提供了风电序列则与之严格对齐）
        if wind_kw is not None and idx < len(wind_kw):
            w_ratio = max(0.0, min(1.0, float(wind_kw[idx]) / 250.0))
            if w_ratio >= 0.96:
                ws = 13.8 + 4.2 * max(0.0, math.sin((hour + 3.0) * math.pi / 12.0))
            else:
                ws = 2.8 + 10.7 * (w_ratio ** 0.36)
        else:
            synoptic = 10.2 + 4.8 * math.cos((hour - 18.0) * math.pi / 72.0)
            katabatic = 2.2 * math.sin((hour + 3.0) * math.pi / 12.0)
            calm_dip = -6.2 * math.exp(-((hour - 104.0) / 11.0) ** 2)
            ws = max(2.2, min(19.5, synoptic + katabatic + calm_dip))

        # 辐照度反演（与光伏序列对齐）
        if pv_kw is not None and idx < len(pv_kw):
            irr = max(0.0, float(pv_kw[idx]) * 3.55)
        else:
            solar_angle = max(0.0, math.sin((hod - 3.5) * math.pi / 19.0))
            blizzard_cloud = 1.0 - 0.58 * math.exp(-((hour - 108.0) / 16.0) ** 2)
            irr = max(0.0, (78.0 + 810.0 * (solar_angle ** 1.35)) * blizzard_cloud)

        # 环境温度（南极夏季基线 -7.5°C + 日变化 + D4~D5 寒潮暴雪骤降）
        diurnal_t = 3.2 * math.sin((hod - 8.5) * math.pi / 12.0)
        cold_snap_t = -14.8 * math.exp(-((hour - 108.0) / 17.5) ** 2)
        temp = -7.5 + diurnal_t + cold_snap_t

        wind_speed_ms.append(round(ws, 2))
        irradiance_wm2.append(round(irr, 1))
        temperature_c.append(round(temp, 1))

        if temp <= -15.5 or (90.0 <= hour <= 124.0):
            regimes.append("blizzard")
        elif ws >= 11.4:
            regimes.append("katabatic_wind")
        else:
            regimes.append("polar_day")

    # 聚合连续极端天气走廊区间，供前端 Canvas 底图高亮
    windows: list[dict] = []
    cur_kind: str | None = None
    cur_start = 0
    for idx, reg in enumerate(regimes):
        if reg in ("blizzard", "katabatic_wind"):
            if cur_kind != reg:
                if cur_kind is not None:
                    windows.append({"kind": cur_kind, "start_idx": cur_start, "end_idx": idx - 1})
                cur_kind = reg
                cur_start = idx
        else:
            if cur_kind is not None:
                windows.append({"kind": cur_kind, "start_idx": cur_start, "end_idx": idx - 1})
                cur_kind = None
    if cur_kind is not None:
        windows.append({"kind": cur_kind, "start_idx": cur_start, "end_idx": len(regimes) - 1})

    return {
        "steps": steps,
        "interval_minutes": interval_minutes,
        "wind_speed_ms": wind_speed_ms,
        "irradiance_wm2": irradiance_wm2,
        "temperature_c": temperature_c,
        "regimes": regimes,
        "windows": windows,
    }


def default_case() -> CaseData:
    """构建南极秦岭站风-光-氢-储-柴-荷高比例新能源孤岛微电网典型算例。"""
    return CaseData(
        station_name="南极秦岭站高比例新能源微电网",
        generators=[
            DieselGenerator(
                id="dg1",
                name="主用极寒柴油机组 1#",
                min_power_kw=50.0,
                max_power_kw=250.0,
                ramp_up_kw_per_step=200.0,
                ramp_down_kw_per_step=200.0,
                ramp_up_kw_per_hour=240.0,
                ramp_down_kw_per_hour=240.0,
                min_up_steps=2,
                min_down_steps=2,
                min_up_minutes=60,
                min_down_minutes=60,
                startup_cost=45.0,
                shutdown_cost=12.0,
                fuel_price_per_liter=14.5,
                grid_forming=True,
                initial_on=False,
                initial_power_kw=0.0,
                initial_down_steps=4,
                fuel_curve=[
                    FuelCurvePoint(power_kw=50.0, liters_per_hour=16.5),
                    FuelCurvePoint(power_kw=120.0, liters_per_hour=31.0),
                    FuelCurvePoint(power_kw=190.0, liters_per_hour=47.5),
                    FuelCurvePoint(power_kw=250.0, liters_per_hour=63.0),
                ],
            ),
            DieselGenerator(
                id="dg2",
                name="备用极寒柴油机组 2#",
                min_power_kw=30.0,
                max_power_kw=150.0,
                ramp_up_kw_per_step=150.0,
                ramp_down_kw_per_step=150.0,
                ramp_up_kw_per_hour=180.0,
                ramp_down_kw_per_hour=180.0,
                min_up_steps=2,
                min_down_steps=2,
                min_up_minutes=60,
                min_down_minutes=60,
                startup_cost=30.0,
                shutdown_cost=8.0,
                fuel_price_per_liter=14.5,
                grid_forming=True,
                initial_on=False,
                initial_power_kw=0.0,
                initial_down_steps=4,
                fuel_curve=[
                    FuelCurvePoint(power_kw=30.0, liters_per_hour=10.8),
                    FuelCurvePoint(power_kw=75.0, liters_per_hour=20.6),
                    FuelCurvePoint(power_kw=115.0, liters_per_hour=30.2),
                    FuelCurvePoint(power_kw=150.0, liters_per_hour=39.8),
                ],
            ),
        ],
        renewables=[
            Renewable(
                id="wind",
                name="抗极寒风电阵列",
                kind="wind",
                capacity_kw=250.0,
                curtailment_cost_per_kwh=0.75,
                forecast_uncertainty_fraction=0.14,
            ),
            Renewable(
                id="pv",
                name="极昼双面光伏阵列",
                kind="pv",
                capacity_kw=260.0,
                curtailment_cost_per_kwh=0.70,
                forecast_uncertainty_fraction=0.10,
            ),
        ],
        batteries=[
            Battery(
                id="bat1",
                name="构网型磷酸铁锂储能 1#",
                capacity_kwh=800.0,
                max_charge_kw=260.0,
                max_discharge_kw=260.0,
                charge_efficiency=0.95,
                discharge_efficiency=0.95,
                min_soc=0.15,
                max_soc=0.92,
                initial_soc=0.55,
                terminal_soc=0.50,
                degradation_cost_per_kwh=0.04,
                grid_forming=True,
                reserve_duration_hours=0.5,
            ),
        ],
        hydrogen_systems=[
            HydrogenSystem(
                id="h2_sys1",
                name="绿电制氢-储氢-燃料电池系统",
                electrolyzer=Electrolyzer(
                    id="ely1",
                    name="PEM 电解槽 1#",
                    min_power_kw=15.0,
                    max_power_kw=180.0,
                    kwh_per_kg_h2=52.0,
                    ramp_up_kw_per_hour=360.0,
                    ramp_down_kw_per_hour=360.0,
                    startup_cost=3.0,
                    om_cost_per_kwh=0.015,
                    initial_on=False,
                    initial_power_kw=0.0,
                ),
                tank=HydrogenTank(
                    id="tank1",
                    name="高压固态/气态储氢罐组",
                    capacity_kg=120.0,
                    min_level_fraction=0.12,
                    max_level_fraction=0.95,
                    initial_level_fraction=0.45,
                    terminal_level_fraction=0.42,
                    self_discharge_per_hour=0.0,
                ),
                fuel_cell=FuelCell(
                    id="fc1",
                    name="氢燃料电池热电联产机组",
                    min_power_kw=10.0,
                    max_power_kw=120.0,
                    kg_h2_per_kwh=0.060,
                    ramp_up_kw_per_hour=240.0,
                    ramp_down_kw_per_hour=240.0,
                    startup_cost=4.0,
                    om_cost_per_kwh=0.025,
                    grid_forming=False,
                    initial_on=False,
                    initial_power_kw=0.0,
                ),
                allow_simultaneous_operation=False,
            )
        ],
        flexible_loads=[
            FlexibleLoad(
                id="flex_heat",
                name="站区柔性电采暖/融雪负荷",
                category="thermal_flexible",
                priority="flexible",
                min_kw=15.0,
                max_kw=65.0,
                nominal_kw=38.0,
                shiftable_energy_kwh=912.0,
                energy_tolerance_fraction=0.10,
                adjustment_cost_per_kwh=0.03,
            ),
            FlexibleLoad(
                id="flex_lab",
                name="可平移科研/制冰后勤负荷",
                category="shiftable",
                priority="deferrable",
                min_kw=0.0,
                max_kw=45.0,
                nominal_kw=18.0,
                shiftable_energy_kwh=432.0,
                energy_tolerance_fraction=0.0,
                adjustment_cost_per_kwh=0.02,
            ),
        ],
        grid=GridConnection(
            islanded=True,
            import_limit_kw=0.0,
            export_limit_kw=0.0,
            import_price_per_kwh=0.0,
            export_price_per_kwh=0.0,
        ),
        security=GridSecurityConfig(
            load_reserve_fraction=0.10,
            wind_reserve_fraction=0.14,
            pv_reserve_fraction=0.10,
            min_grid_forming_ratio=0.35,
            min_grid_forming_kw=80.0,
            max_renewable_penetration=1.0,
            max_lost_load_fraction=0.25,
            renewable_curtailment_penalty=0.70,
            lost_load_penalty=20000.0,
            diesel_carbon_kg_per_liter=2.68,
            baseline_diesel_l_per_kwh=0.28,
        ),
        forecast=Forecast(
            demand_kw=_qinling_demand_profile(),
            wind_kw=_qinling_wind_profile(),
            pv_kw=_qinling_pv_profile(),
            reserve_fraction=0.10,
        ),
        fuel_price_per_liter=14.5,
    )
