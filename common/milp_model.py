from __future__ import annotations

from typing import Any

from pyomo.environ import (
    Binary,
    ConcreteModel,
    Constraint,
    Integers,
    NonNegativeReals,
    Objective,
    Set,
    Var,
    minimize,
)

from .schemas import CaseData, CoordinationGuidance, Horizon, RuntimeState


def _lower_convex_hull_segments(
    pts: list[tuple[float, float]],
) -> tuple[list[tuple[float, float, float, float]], float]:
    """计算分段油耗折线的下凸包及原折点相对下凸包的最大相对偏差。"""
    hull: list[tuple[float, float]] = []
    for p in pts:
        while len(hull) >= 2:
            x1, y1 = hull[-2]
            x2, y2 = hull[-1]
            x3, y3 = p
            # 叉积 <= 0 表示中间点在下凸包上方或共线（形成微凹），剔除
            if (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) <= 1e-9:
                hull.pop()
            else:
                break
        hull.append(p)

    segs: list[tuple[float, float, float, float]] = []
    for i in range(len(hull) - 1):
        p0, f0 = hull[i]
        p1, f1 = hull[i + 1]
        slope = (f1 - f0) / max(1e-9, p1 - p0)
        intercept = f0 - slope * p0
        segs.append((p0, p1, slope, intercept))

    max_rel_err = 0.0
    for px, fy in pts:
        hull_y = max(sl * px + ic for _p0, _p1, sl, ic in segs)
        rel = abs(fy - hull_y) / max(1e-6, abs(fy))
        if rel > max_rel_err:
            max_rel_err = rel
    return segs, max_rel_err


def build_dispatch_model(
    case: CaseData,
    horizon: Horizon,
    baseline: dict[str, list[float]] | None = None,
    guidance: CoordinationGuidance | None = None,
    runtime_state: RuntimeState | None = None,
    start_hour: float = 0.0,
    forecast_override: dict[str, list[float]] | None = None,
    *,
    strict_zero_slack: bool = False,
    force_battery_excl_steps: set[int] | None = None,
    grid_forming_bat_bonus_kw: float = 0.0,
    clustered_gen_counts: dict[str, int] | None = None,
) -> ConcreteModel:
    """构建南极秦岭站高比例新能源微电网 MILP 优化调度模型。

    协调资源：风电、光伏、电解槽制氢、储氢罐、氢燃料电池、构网型电化学储能、
    极寒柴油发电机组、分级柔性/可平移负荷（及可选联络线）。
    """
    forecast = case.forecast_for(horizon, start_hour=start_hour, override=forecast_override)
    dt = horizon.step_hours
    interval_min = horizon.interval_minutes

    model = ConcreteModel(name=f"{horizon.name.value}_qinling_microgrid_milp")
    model.T = Set(initialize=range(horizon.steps), ordered=True)
    model.G = Set(initialize=[g.id for g in case.generators], ordered=True)
    model.R = Set(initialize=[r.id for r in case.renewables], ordered=True)
    model.B = Set(initialize=[b.id for b in case.batteries], ordered=True)
    model.H = Set(initialize=[h.id for h in case.hydrogen_systems], ordered=True)
    model.F = Set(initialize=[f.id for f in case.flexible_loads], ordered=True)

    generators = {g.id: g for g in case.generators}
    renewables = {r.id: r for r in case.renewables}
    batteries = {b.id: b for b in case.batteries}
    hydrogens = {h.id: h for h in case.hydrogen_systems}
    flex_loads = {f.id: f for f in case.flexible_loads}

    # 按同类型装机容量分摊预测功率，避免多场站重复叠加
    kind_capacity: dict[str, float] = {"wind": 0.0, "pv": 0.0}
    for ren in case.renewables:
        kind_capacity[ren.kind] += ren.capacity_kw
    renewable_available: dict[tuple[str, int], float] = {}
    for ren in case.renewables:
        key = "wind_kw" if ren.kind == "wind" else "pv_kw"
        share = ren.capacity_kw / kind_capacity[ren.kind] if kind_capacity[ren.kind] > 0 else 1.0
        for t in range(horizon.steps):
            renewable_available[(ren.id, t)] = min(forecast[key][t] * share, ren.capacity_kw)

    # 保存上下文元数据供结果抽取与校核使用
    model._case = case
    model._horizon = horizon
    model._forecast = forecast
    model._renewable_available = renewable_available
    model._runtime_state = runtime_state
    model._guidance = guidance

    # 统一合并基线参数（兼容既有 baseline 入参及新版 guidance 结构）
    effective_baseline = dict(guidance.generator_baseline_kw) if guidance and guidance.generator_baseline_kw else {}
    if baseline:
        effective_baseline.update(baseline)

    # ==========================
    # 1. 决策变量定义
    # ==========================
    # 1.1 柴油发电机组变量与凸块分解精确分段线性油耗变量
    # 数学等价优化：支持同型集群整型在线台数 (K>=2) 与单机严格 Binary (K==1)，startup/shutdown 紧松弛自动取整数
    gen_counts = {g.id: max(1, int((clustered_gen_counts or {}).get(g.id, 1))) for g in case.generators}
    model.unit_on = Var(
        model.G,
        model.T,
        domain=Integers,
        bounds=lambda m, g, t: (0, gen_counts[g]),
    )
    model.startup = Var(
        model.G,
        model.T,
        domain=NonNegativeReals,
        bounds=lambda m, g, t: (0.0, float(gen_counts[g])),
    )
    model.shutdown = Var(
        model.G,
        model.T,
        domain=NonNegativeReals,
        bounds=lambda m, g, t: (0.0, float(gen_counts[g])),
    )
    model.power = Var(model.G, model.T, domain=NonNegativeReals)
    model.fuel_lph = Var(model.G, model.T, domain=NonNegativeReals)

    # 将每台柴发的分段油耗曲线按斜率单调递增划分为极小凸块：
    # - 凸曲线或仅存在 <=1.2% 微小插值下凹（低于常规 MIP Gap）：用下凸包线性上镜图（0 二进制）；
    # - 显著非凸曲线（>1.2%）：按凸块分解保留精确非凸二进制。
    gen_convex_blocks: dict[str, list[list[tuple[float, float, float, float]]]] = {}
    for g_obj in case.generators:
        pts_xy = [(float(p.power_kw), float(p.liters_per_hour)) for p in g_obj.fuel_curve]
        hull_segs, max_rel_err = _lower_convex_hull_segments(pts_xy)
        if max_rel_err <= 0.012 or gen_counts[g_obj.id] > 1:
            gen_convex_blocks[g_obj.id] = [hull_segs]
        else:
            segs: list[tuple[float, float, float, float]] = []
            for s in range(len(pts_xy) - 1):
                p0, f0 = pts_xy[s]
                p1, f1 = pts_xy[s + 1]
                slope = (f1 - f0) / max(1e-9, p1 - p0)
                intercept = f0 - slope * p0
                segs.append((p0, p1, slope, intercept))
            blocks: list[list[tuple[float, float, float, float]]] = []
            for seg in segs:
                if not blocks or seg[2] < blocks[-1][-1][2] - 1e-7:
                    blocks.append([seg])
                else:
                    blocks[-1].append(seg)
            gen_convex_blocks[g_obj.id] = blocks

    nonconvex_block_ids = [
        (gid, b_idx)
        for gid, blks in gen_convex_blocks.items()
        if len(blks) > 1
        for b_idx in range(len(blks))
    ]
    nonconvex_free_bin_ids = [
        (gid, b_idx)
        for gid, blks in gen_convex_blocks.items()
        if len(blks) > 1
        for b_idx in range(1, len(blks))
    ]
    model.FUEL_BLK = Set(dimen=2, initialize=nonconvex_block_ids, ordered=True)
    model.FUEL_BLK_BIN = Set(dimen=2, initialize=nonconvex_free_bin_ids, ordered=True)
    model.fuel_block_bin = Var(model.FUEL_BLK_BIN, model.T, domain=Binary)
    model.fuel_block_p = Var(model.FUEL_BLK, model.T, domain=NonNegativeReals)
    model.fuel_block_f = Var(model.FUEL_BLK, model.T, domain=NonNegativeReals)

    # 1.2 风光新能源变量
    model.renewable_dispatch = Var(model.R, model.T, domain=NonNegativeReals)
    model.renewable_curtailment = Var(model.R, model.T, domain=NonNegativeReals)

    # 1.3 电化学储能变量（仅在潜在余电弃风时段或后验指定时段启用站级互斥二进制，其余时段由效率损耗+降解成本天然防环流）
    model.charge = Var(model.B, model.T, domain=NonNegativeReals)
    model.discharge = Var(model.B, model.T, domain=NonNegativeReals)
    model.soc = Var(model.B, model.T, domain=NonNegativeReals)  # 单位: kWh
    min_flex_sum = sum(f.min_kw for f in case.flexible_loads)
    bat_excl_steps: set[int] = set(force_battery_excl_steps or set())
    if len(case.batteries) > 0:
        for t_idx in range(horizon.steps):
            ren_t = sum(renewable_available[(r.id, t_idx)] for r in case.renewables)
            if ren_t > forecast["demand_kw"][t_idx] + min_flex_sum + 1e-3:
                bat_excl_steps.add(t_idx)
    model.T_BAT_EXCL = Set(initialize=sorted(bat_excl_steps), ordered=True)
    if len(case.batteries) > 0 and len(bat_excl_steps) > 0:
        model.station_charge_mode = Var(model.T_BAT_EXCL, domain=Binary)
    model.battery_reserve = Var(model.B, model.T, domain=NonNegativeReals)
    model.bat_term_pos = Var(model.B, domain=NonNegativeReals)
    model.bat_term_neg = Var(model.B, domain=NonNegativeReals)

    # 1.4 氢能系统变量（电解槽、储氢罐、氢燃料电池；启停变量紧线性化无需重复 Binary）
    model.ely_on = Var(model.H, model.T, domain=Binary)
    model.ely_startup = Var(model.H, model.T, domain=NonNegativeReals, bounds=(0.0, 1.0))
    model.ely_power = Var(model.H, model.T, domain=NonNegativeReals)
    model.fc_on = Var(model.H, model.T, domain=Binary)
    model.fc_startup = Var(model.H, model.T, domain=NonNegativeReals, bounds=(0.0, 1.0))
    model.fc_power = Var(model.H, model.T, domain=NonNegativeReals)
    model.h2_level = Var(model.H, model.T, domain=NonNegativeReals)  # 单位: kg H2
    model.fc_reserve = Var(model.H, model.T, domain=NonNegativeReals)
    model.h2_term_pos = Var(model.H, domain=NonNegativeReals)
    model.h2_term_neg = Var(model.H, domain=NonNegativeReals)

    # 1.5 分级柔性/可平移负荷变量
    model.flex_power = Var(model.F, model.T, domain=NonNegativeReals)
    model.flex_dev_pos = Var(model.F, model.T, domain=NonNegativeReals)
    model.flex_dev_neg = Var(model.F, model.T, domain=NonNegativeReals)

    # 1.6 联络线（孤岛模式下跳过并网方向二进制）与电网安全变量
    model.grid_import = Var(model.T, domain=NonNegativeReals)
    model.grid_export = Var(model.T, domain=NonNegativeReals)
    if not case.grid.islanded:
        model.grid_import_mode = Var(model.T, domain=Binary)
    model.reserve = Var(model.T, domain=NonNegativeReals)
    model.reserve_required = Var(model.T, domain=NonNegativeReals)
    slack_ub = 0.0 if strict_zero_slack else None
    model.reserve_shortfall = Var(model.T, domain=NonNegativeReals, bounds=(0.0, slack_ub))
    model.grid_forming_shortfall = Var(model.T, domain=NonNegativeReals, bounds=(0.0, slack_ub))
    model.lost_load = Var(model.T, domain=NonNegativeReals, bounds=(0.0, slack_ub))

    # ==========================
    # 2. 柴油发电机组与精确分段线性油耗约束
    # ==========================
    convex_seg_ids = [
        (gid, s_idx)
        for gid, blks in gen_convex_blocks.items()
        if len(blks) == 1
        for s_idx in range(len(blks[0]))
    ]
    model.CONVEX_FUEL_SEG = Set(dimen=2, initialize=convex_seg_ids, ordered=True)

    def convex_fuel_epi_rule(m: ConcreteModel, g: str, s: int, t: int) -> Any:
        _p0, _p1, slope, intercept = gen_convex_blocks[g][0][s]
        return m.fuel_lph[g, t] >= slope * m.power[g, t] + intercept * m.unit_on[g, t]

    model.convex_fuel_epigraph = Constraint(model.CONVEX_FUEL_SEG, model.T, rule=convex_fuel_epi_rule)

    nonconvex_gen_ids = [gid for gid, blks in gen_convex_blocks.items() if len(blks) > 1]
    model.G_NONCONVEX = Set(initialize=nonconvex_gen_ids, ordered=True)

    def _block_indicator(m: ConcreteModel, g: str, b_idx: int, t: int) -> Any:
        if b_idx == 0:
            n_blks = len(gen_convex_blocks[g])
            return m.unit_on[g, t] - sum(m.fuel_block_bin[g, k, t] for k in range(1, n_blks))
        return m.fuel_block_bin[g, b_idx, t]

    model.nonconvex_block_sum = Constraint(
        model.G_NONCONVEX,
        model.T,
        rule=lambda m, g, t: sum(m.fuel_block_bin[g, k, t] for k in range(1, len(gen_convex_blocks[g]))) <= m.unit_on[g, t],
    )
    model.nonconvex_block_p_min = Constraint(
        model.FUEL_BLK,
        model.T,
        rule=lambda m, g, b_idx, t: m.fuel_block_p[g, b_idx, t] >= gen_convex_blocks[g][b_idx][0][0] * _block_indicator(m, g, b_idx, t),
    )
    model.nonconvex_block_p_max = Constraint(
        model.FUEL_BLK,
        model.T,
        rule=lambda m, g, b_idx, t: m.fuel_block_p[g, b_idx, t] <= gen_convex_blocks[g][b_idx][-1][1] * _block_indicator(m, g, b_idx, t),
    )
    model.nonconvex_power_sum = Constraint(
        model.G_NONCONVEX,
        model.T,
        rule=lambda m, g, t: m.power[g, t] == sum(m.fuel_block_p[g, b_idx, t] for b_idx in range(len(gen_convex_blocks[g]))),
    )
    model.nonconvex_fuel_sum = Constraint(
        model.G_NONCONVEX,
        model.T,
        rule=lambda m, g, t: m.fuel_lph[g, t] == sum(m.fuel_block_f[g, b_idx, t] for b_idx in range(len(gen_convex_blocks[g]))),
    )

    nonconvex_seg_ids = [
        (gid, b_idx, s_idx)
        for gid, blks in gen_convex_blocks.items()
        if len(blks) > 1
        for b_idx, segs in enumerate(blks)
        for s_idx in range(len(segs))
    ]
    model.NONCONVEX_FUEL_SEG = Set(dimen=3, initialize=nonconvex_seg_ids, ordered=True)
    model.nonconvex_fuel_epigraph = Constraint(
        model.NONCONVEX_FUEL_SEG,
        model.T,
        rule=lambda m, g, b_idx, s, t: m.fuel_block_f[g, b_idx, t]
        >= gen_convex_blocks[g][b_idx][s][2] * m.fuel_block_p[g, b_idx, t]
        + gen_convex_blocks[g][b_idx][s][3] * _block_indicator(m, g, b_idx, t),
    )

    model.generator_min_power = Constraint(
        model.G, model.T, rule=lambda m, g, t: m.power[g, t] >= generators[g].min_power_kw * m.unit_on[g, t]
    )
    model.generator_max_power = Constraint(
        model.G, model.T, rule=lambda m, g, t: m.power[g, t] <= generators[g].max_power_kw * m.unit_on[g, t]
    )

    def _gen_init_on(gid: str) -> int:
        if runtime_state and gid in runtime_state.generator_on:
            return int(runtime_state.generator_on[gid])
        return int(generators[gid].initial_on)

    def _gen_init_power(gid: str) -> float:
        if runtime_state and gid in runtime_state.generator_power_kw:
            return float(runtime_state.generator_power_kw[gid])
        return float(generators[gid].initial_power_kw) if generators[gid].initial_on else 0.0

    def _gen_init_up(gid: str) -> int:
        if runtime_state and gid in runtime_state.generator_up_steps:
            return int(runtime_state.generator_up_steps[gid])
        return int(generators[gid].initial_up_steps)

    def _gen_init_down(gid: str) -> int:
        if runtime_state and gid in runtime_state.generator_down_steps:
            return int(runtime_state.generator_down_steps[gid])
        return int(generators[gid].initial_down_steps)

    def transition_rule(m: ConcreteModel, g: str, t: int) -> Any:
        prev_on = _gen_init_on(g) if t == 0 else m.unit_on[g, t - 1]
        return m.unit_on[g, t] - prev_on == m.startup[g, t] - m.shutdown[g, t]

    model.commitment_transition = Constraint(model.G, model.T, rule=transition_rule)
    model.start_stop_exclusive = Constraint(
        model.G, model.T, rule=lambda m, g, t: m.startup[g, t] + m.shutdown[g, t] <= gen_counts[g]
    )
    model.startup_upper = Constraint(model.G, model.T, rule=lambda m, g, t: m.startup[g, t] <= m.unit_on[g, t])
    model.shutdown_upper = Constraint(
        model.G, model.T, rule=lambda m, g, t: m.shutdown[g, t] <= gen_counts[g] - m.unit_on[g, t]
    )

    # 对称柴发机组启停序破缺（仅当参数、初态及基线完全同构时启用，数学等价、消除组合爆炸）
    sym_groups: dict[tuple[Any, ...], list[str]] = {}
    for g_obj in case.generators:
        gid = g_obj.id
        g_base = tuple(round(float(x), 3) for x in effective_baseline.get(gid, [])) if gid in effective_baseline else ()
        sig = (
            round(g_obj.min_power_kw, 4),
            round(g_obj.max_power_kw, 4),
            round(g_obj.ramp_up_kw_per_hour, 4),
            round(g_obj.ramp_down_kw_per_hour, 4),
            g_obj.effective_min_up_steps(interval_min),
            g_obj.effective_min_down_steps(interval_min),
            round(g_obj.startup_cost, 4),
            round(g_obj.shutdown_cost, 4),
            round(g_obj.fuel_price_per_liter, 4),
            bool(g_obj.grid_forming),
            tuple((round(p.power_kw, 4), round(p.liters_per_hour, 4)) for p in g_obj.fuel_curve),
            _gen_init_on(gid),
            round(_gen_init_power(gid), 4),
            _gen_init_up(gid),
            _gen_init_down(gid),
            g_base,
        )
        sym_groups.setdefault(sig, []).append(gid)
    sym_pairs = [
        (grp[i], grp[i + 1])
        for grp in sym_groups.values()
        if len(grp) > 1
        for i in range(len(grp) - 1)
    ]
    if sym_pairs:
        model.GEN_SYM_PAIRS = Set(dimen=2, initialize=sym_pairs, ordered=True)
        model.gen_symmetry_break = Constraint(
            model.GEN_SYM_PAIRS,
            model.T,
            rule=lambda m, g1, g2, t: m.unit_on[g1, t] >= m.unit_on[g2, t],
        )

    def ramp_up_rule(m: ConcreteModel, g: str, t: int) -> Any:
        gen = generators[g]
        ru = gen.effective_ramp_up(dt)
        su_ramp = max(gen.min_power_kw, ru)
        prev_p = _gen_init_power(g) if t == 0 else m.power[g, t - 1]
        prev_u = _gen_init_on(g) if t == 0 else m.unit_on[g, t - 1]
        return m.power[g, t] - prev_p <= ru * prev_u + su_ramp * m.startup[g, t]

    def ramp_down_rule(m: ConcreteModel, g: str, t: int) -> Any:
        gen = generators[g]
        rd = gen.effective_ramp_down(dt)
        sd_ramp = max(gen.min_power_kw, rd)
        prev_p = _gen_init_power(g) if t == 0 else m.power[g, t - 1]
        return prev_p - m.power[g, t] <= rd * m.unit_on[g, t] + sd_ramp * m.shutdown[g, t]

    model.ramp_up = Constraint(model.G, model.T, rule=ramp_up_rule)
    model.ramp_down = Constraint(model.G, model.T, rule=ramp_down_rule)

    def min_up_rule(m: ConcreteModel, g: str, t: int) -> Any:
        gen = generators[g]
        min_up = gen.effective_min_up_steps(interval_min)
        if gen_counts[g] == 1 and _gen_init_on(g) == 1:
            init_up = _gen_init_up(g)
            rem_up = max(0, min_up - init_up) if init_up > 0 else 0
            if t < rem_up:
                return m.unit_on[g, t] == 1
        start = max(0, t - min_up + 1)
        return sum(m.startup[g, k] for k in range(start, t + 1)) <= m.unit_on[g, t]

    def min_down_rule(m: ConcreteModel, g: str, t: int) -> Any:
        gen = generators[g]
        min_dn = gen.effective_min_down_steps(interval_min)
        if gen_counts[g] == 1 and _gen_init_on(g) == 0:
            init_dn = _gen_init_down(g)
            rem_dn = max(0, min_dn - init_dn) if init_dn > 0 else 0
            if t < rem_dn:
                return m.unit_on[g, t] == 0
        start = max(0, t - min_dn + 1)
        return sum(m.shutdown[g, k] for k in range(start, t + 1)) <= gen_counts[g] - m.unit_on[g, t]

    model.minimum_up_time = Constraint(model.G, model.T, rule=min_up_rule)
    model.minimum_down_time = Constraint(model.G, model.T, rule=min_down_rule)

    # ==========================
    # 3. 风光新能源消纳约束
    # ==========================
    def renewable_available_rule(m: ConcreteModel, r: str, t: int) -> Any:
        return m.renewable_dispatch[r, t] + m.renewable_curtailment[r, t] == renewable_available[(r, t)]

    model.renewable_available = Constraint(model.R, model.T, rule=renewable_available_rule)

    if case.security.max_renewable_penetration < 1.0 - 1e-6:
        def max_penetration_rule(m: ConcreteModel, t: int) -> Any:
            total_ren = sum(m.renewable_dispatch[r, t] for r in m.R)
            sink_power = (
                forecast["demand_kw"][t]
                + sum(m.flex_power[f, t] for f in m.F)
                + sum(m.charge[b, t] for b in m.B)
                + sum(m.ely_power[h, t] for h in m.H)
            )
            return total_ren <= case.security.max_renewable_penetration * sink_power

        model.max_renewable_penetration = Constraint(model.T, rule=max_penetration_rule)

    # ==========================
    # 4. 电化学储能约束（含能量受限旋转备用与末态软追踪）
    # ==========================
    def _bat_init_kwh(bid: str) -> float:
        bat = batteries[bid]
        soc_frac = runtime_state.battery_soc[bid] if (runtime_state and bid in runtime_state.battery_soc) else bat.initial_soc
        soc_frac = min(bat.max_soc, max(bat.min_soc, float(soc_frac)))
        return soc_frac * bat.capacity_kwh

    def storage_soc_rule(m: ConcreteModel, b: str, t: int) -> Any:
        bat = batteries[b]
        prev_e = _bat_init_kwh(b) if t == 0 else m.soc[b, t - 1]
        return m.soc[b, t] == prev_e + bat.charge_efficiency * m.charge[b, t] * dt - m.discharge[b, t] * dt / bat.discharge_efficiency

    model.soc_transition = Constraint(model.B, model.T, rule=storage_soc_rule)
    model.storage_soc_min = Constraint(model.B, model.T, rule=lambda m, b, t: m.soc[b, t] >= batteries[b].min_soc * batteries[b].capacity_kwh)
    model.storage_soc_max = Constraint(model.B, model.T, rule=lambda m, b, t: m.soc[b, t] <= batteries[b].max_soc * batteries[b].capacity_kwh)
    if len(case.batteries) > 0:
        def charge_mode_limit_rule(m: ConcreteModel, b: str, t: int) -> Any:
            if t in bat_excl_steps:
                return m.charge[b, t] <= batteries[b].max_charge_kw * m.station_charge_mode[t]
            return m.charge[b, t] <= batteries[b].max_charge_kw

        def discharge_mode_limit_rule(m: ConcreteModel, b: str, t: int) -> Any:
            if t in bat_excl_steps:
                return m.discharge[b, t] <= batteries[b].max_discharge_kw * (1 - m.station_charge_mode[t])
            return m.discharge[b, t] <= batteries[b].max_discharge_kw

        model.charge_mode_limit = Constraint(model.B, model.T, rule=charge_mode_limit_rule)
        model.discharge_mode_limit = Constraint(model.B, model.T, rule=discharge_mode_limit_rule)

    # 储能旋转备用同时受功率裕度与当前 SOC 可持续放电能量约束
    model.battery_reserve_power_cap = Constraint(
        model.B, model.T, rule=lambda m, b, t: m.battery_reserve[b, t] <= batteries[b].max_discharge_kw
    )
    model.battery_reserve_power_headroom = Constraint(
        model.B, model.T, rule=lambda m, b, t: m.battery_reserve[b, t] <= batteries[b].max_discharge_kw - m.discharge[b, t] + m.charge[b, t]
    )
    model.battery_reserve_energy = Constraint(
        model.B,
        model.T,
        rule=lambda m, b, t: m.battery_reserve[b, t] * batteries[b].reserve_duration_hours
        <= (m.soc[b, t] - batteries[b].min_soc * batteries[b].capacity_kwh) * batteries[b].discharge_efficiency,
    )

    def terminal_soc_rule(m: ConcreteModel, b: str) -> Any:
        bat = batteries[b]
        target_frac: float | None = None
        if guidance and b in guidance.battery_terminal_soc:
            target_frac = guidance.battery_terminal_soc[b]
        elif bat.terminal_soc is not None:
            target_frac = bat.terminal_soc
        if target_frac is None:
            return Constraint.Skip
        target_kwh = min(bat.max_soc, max(bat.min_soc, target_frac)) * bat.capacity_kwh
        return m.soc[b, horizon.steps - 1] - target_kwh == m.bat_term_pos[b] - m.bat_term_neg[b]

    model.terminal_soc = Constraint(model.B, rule=terminal_soc_rule)

    # 储能日动作次数上限约束（全站共享充放切换次数 + 各组电池独立日等效循环吞吐上限）
    steps_per_day = max(1, int(round(24.0 / dt)))
    day_windows = [
        list(range(start, min(start + steps_per_day, horizon.steps)))
        for start in range(0, horizon.steps, steps_per_day)
    ]
    model.DAY = Set(initialize=range(len(day_windows)), ordered=True)

    def _effective_window_cycles(bid: str, d_idx: int) -> float:
        bat = batteries[bid]
        w_steps = day_windows[d_idx]
        w_frac = len(w_steps) / float(steps_per_day)
        base_cycles = bat.max_daily_cycles * w_frac
        if (
            guidance
            and bid in guidance.battery_remaining_cycles
            and len(day_windows) == 1
            and w_frac < 0.99
        ):
            rem = float(guidance.battery_remaining_cycles[bid])
            return max(0.15, min(base_cycles * 1.35, rem))
        return max(0.15, base_cycles)

    def bat_daily_cycle_energy_rule(m: ConcreteModel, b: str, d: int) -> Any:
        bat = batteries[b]
        w_steps = day_windows[d]
        usable_kwh = max(1.0, (bat.max_soc - bat.min_soc) * bat.capacity_kwh)
        eff_cycles = _effective_window_cycles(b, d)
        throughput = 0.5 * sum(
            bat.charge_efficiency * m.charge[b, t] * dt + (m.discharge[b, t] * dt) / bat.discharge_efficiency
            for t in w_steps
        )
        return throughput <= eff_cycles * usable_kwh

    model.bat_daily_cycle_energy = Constraint(model.B, model.DAY, rule=bat_daily_cycle_energy_rule)

    # ==========================
    # 5. 氢能系统约束（电解槽制氢 + 储氢罐 + 燃料电池发电）
    # ==========================
    def _ely_init_on(hid: str) -> int:
        if runtime_state and hid in runtime_state.electrolyzer_on:
            return int(runtime_state.electrolyzer_on[hid])
        return int(hydrogens[hid].electrolyzer.initial_on)

    def _ely_init_p(hid: str) -> float:
        if runtime_state and hid in runtime_state.electrolyzer_power_kw:
            return float(runtime_state.electrolyzer_power_kw[hid])
        ely = hydrogens[hid].electrolyzer
        return float(ely.initial_power_kw) if ely.initial_on else 0.0

    def _fc_init_on(hid: str) -> int:
        if runtime_state and hid in runtime_state.fuel_cell_on:
            return int(runtime_state.fuel_cell_on[hid])
        return int(hydrogens[hid].fuel_cell.initial_on)

    def _fc_init_p(hid: str) -> float:
        if runtime_state and hid in runtime_state.fuel_cell_power_kw:
            return float(runtime_state.fuel_cell_power_kw[hid])
        fc = hydrogens[hid].fuel_cell
        return float(fc.initial_power_kw) if fc.initial_on else 0.0

    def _ely_init_up(hid: str) -> int:
        if runtime_state and hid in runtime_state.electrolyzer_up_steps:
            return int(runtime_state.electrolyzer_up_steps[hid])
        return 0

    def _fc_init_up(hid: str) -> int:
        if runtime_state and hid in runtime_state.fuel_cell_up_steps:
            return int(runtime_state.fuel_cell_up_steps[hid])
        return 0

    def _h2_init_kg(hid: str) -> float:
        tank = hydrogens[hid].tank
        min_kg = tank.min_level_fraction * tank.capacity_kg
        max_kg = tank.max_level_fraction * tank.capacity_kg
        if runtime_state and hid in runtime_state.hydrogen_level_kg:
            return min(max_kg, max(min_kg, float(runtime_state.hydrogen_level_kg[hid])))
        return tank.initial_level_fraction * tank.capacity_kg

    model.ely_min_power = Constraint(
        model.H, model.T, rule=lambda m, h, t: m.ely_power[h, t] >= hydrogens[h].electrolyzer.min_power_kw * m.ely_on[h, t]
    )
    model.ely_max_power = Constraint(
        model.H, model.T, rule=lambda m, h, t: m.ely_power[h, t] <= hydrogens[h].electrolyzer.max_power_kw * m.ely_on[h, t]
    )
    model.ely_startup_rule = Constraint(
        model.H,
        model.T,
        rule=lambda m, h, t: m.ely_startup[h, t] >= m.ely_on[h, t] - (_ely_init_on(h) if t == 0 else m.ely_on[h, t - 1]),
    )
    model.ely_startup_upper_on = Constraint(model.H, model.T, rule=lambda m, h, t: m.ely_startup[h, t] <= m.ely_on[h, t])
    model.ely_startup_upper_prev = Constraint(
        model.H,
        model.T,
        rule=lambda m, h, t: m.ely_startup[h, t] <= 1 - (_ely_init_on(h) if t == 0 else m.ely_on[h, t - 1]),
    )

    def ely_ramp_up_rule(m: ConcreteModel, h: str, t: int) -> Any:
        ely = hydrogens[h].electrolyzer
        ru = ely.ramp_up_kw_per_hour * dt
        su = max(ely.min_power_kw, ru)
        prev_p = _ely_init_p(h) if t == 0 else m.ely_power[h, t - 1]
        prev_u = _ely_init_on(h) if t == 0 else m.ely_on[h, t - 1]
        return m.ely_power[h, t] - prev_p <= ru * prev_u + su * m.ely_startup[h, t]

    def ely_ramp_down_rule(m: ConcreteModel, h: str, t: int) -> Any:
        ely = hydrogens[h].electrolyzer
        rd = ely.ramp_down_kw_per_hour * dt
        sd = max(ely.min_power_kw, rd)
        prev_p = _ely_init_p(h) if t == 0 else m.ely_power[h, t - 1]
        return prev_p - m.ely_power[h, t] <= rd * m.ely_on[h, t] + sd * (1 - m.ely_on[h, t])

    model.ely_ramp_up = Constraint(model.H, model.T, rule=ely_ramp_up_rule)
    model.ely_ramp_down = Constraint(model.H, model.T, rule=ely_ramp_down_rule)

    def ely_min_up_rule(m: ConcreteModel, h: str, t: int) -> Any:
        min_up = min(horizon.steps, hydrogens[h].electrolyzer.effective_min_up_steps(interval_min))
        if min_up <= 1:
            return Constraint.Skip
        if _ely_init_on(h) == 1:
            init_up = _ely_init_up(h)
            rem_up = max(0, min_up - init_up) if init_up > 0 else 0
            if t < rem_up:
                return m.ely_on[h, t] == 1
        start = max(0, t - min_up + 1)
        return sum(m.ely_startup[h, k] for k in range(start, t + 1)) <= m.ely_on[h, t]

    model.ely_min_up_time = Constraint(model.H, model.T, rule=ely_min_up_rule)

    model.fc_min_power = Constraint(
        model.H, model.T, rule=lambda m, h, t: m.fc_power[h, t] >= hydrogens[h].fuel_cell.min_power_kw * m.fc_on[h, t]
    )
    model.fc_max_power = Constraint(
        model.H, model.T, rule=lambda m, h, t: m.fc_power[h, t] <= hydrogens[h].fuel_cell.max_power_kw * m.fc_on[h, t]
    )
    model.fc_startup_rule = Constraint(
        model.H,
        model.T,
        rule=lambda m, h, t: m.fc_startup[h, t] >= m.fc_on[h, t] - (_fc_init_on(h) if t == 0 else m.fc_on[h, t - 1]),
    )
    model.fc_startup_upper_on = Constraint(model.H, model.T, rule=lambda m, h, t: m.fc_startup[h, t] <= m.fc_on[h, t])
    model.fc_startup_upper_prev = Constraint(
        model.H,
        model.T,
        rule=lambda m, h, t: m.fc_startup[h, t] <= 1 - (_fc_init_on(h) if t == 0 else m.fc_on[h, t - 1]),
    )

    def fc_ramp_up_rule(m: ConcreteModel, h: str, t: int) -> Any:
        fc = hydrogens[h].fuel_cell
        ru = fc.ramp_up_kw_per_hour * dt
        su = max(fc.min_power_kw, ru)
        prev_p = _fc_init_p(h) if t == 0 else m.fc_power[h, t - 1]
        prev_u = _fc_init_on(h) if t == 0 else m.fc_on[h, t - 1]
        return m.fc_power[h, t] - prev_p <= ru * prev_u + su * m.fc_startup[h, t]

    def fc_ramp_down_rule(m: ConcreteModel, h: str, t: int) -> Any:
        fc = hydrogens[h].fuel_cell
        rd = fc.ramp_down_kw_per_hour * dt
        sd = max(fc.min_power_kw, rd)
        prev_p = _fc_init_p(h) if t == 0 else m.fc_power[h, t - 1]
        return prev_p - m.fc_power[h, t] <= rd * m.fc_on[h, t] + sd * (1 - m.fc_on[h, t])

    model.fc_ramp_up = Constraint(model.H, model.T, rule=fc_ramp_up_rule)
    model.fc_ramp_down = Constraint(model.H, model.T, rule=fc_ramp_down_rule)

    def fc_min_up_rule(m: ConcreteModel, h: str, t: int) -> Any:
        min_up = min(horizon.steps, hydrogens[h].fuel_cell.effective_min_up_steps(interval_min))
        if min_up <= 1:
            return Constraint.Skip
        if _fc_init_on(h) == 1:
            init_up = _fc_init_up(h)
            rem_up = max(0, min_up - init_up) if init_up > 0 else 0
            if t < rem_up:
                return m.fc_on[h, t] == 1
        start = max(0, t - min_up + 1)
        return sum(m.fc_startup[h, k] for k in range(start, t + 1)) <= m.fc_on[h, t]

    model.fc_min_up_time = Constraint(model.H, model.T, rule=fc_min_up_rule)

    # 防止电-氢-电同时运行环流
    def h2_exclusive_rule(m: ConcreteModel, h: str, t: int) -> Any:
        if hydrogens[h].allow_simultaneous_operation:
            return Constraint.Skip
        return m.ely_on[h, t] + m.fc_on[h, t] <= 1

    model.hydrogen_exclusive = Constraint(model.H, model.T, rule=h2_exclusive_rule)

    # 储氢罐质量守恒动力学 (kg H2)
    def h2_balance_rule(m: ConcreteModel, h: str, t: int) -> Any:
        hs = hydrogens[h]
        prev_kg = _h2_init_kg(h) if t == 0 else m.h2_level[h, t - 1]
        retention = max(0.0, 1.0 - hs.tank.self_discharge_per_hour * dt)
        prod_kg = m.ely_power[h, t] * dt / hs.electrolyzer.kwh_per_kg_h2
        cons_kg = m.fc_power[h, t] * dt * hs.fuel_cell.kg_h2_per_kwh
        return m.h2_level[h, t] == retention * prev_kg + prod_kg - cons_kg

    model.h2_balance = Constraint(model.H, model.T, rule=h2_balance_rule)
    model.h2_level_min = Constraint(
        model.H, model.T, rule=lambda m, h, t: m.h2_level[h, t] >= hydrogens[h].tank.min_level_fraction * hydrogens[h].tank.capacity_kg
    )
    model.h2_level_max = Constraint(
        model.H, model.T, rule=lambda m, h, t: m.h2_level[h, t] <= hydrogens[h].tank.max_level_fraction * hydrogens[h].tank.capacity_kg
    )

    # 燃料电池旋转备用（受在线功率裕度与储氢罐可用氢气余量双约束）
    model.fc_reserve_power = Constraint(
        model.H,
        model.T,
        rule=lambda m, h, t: m.fc_reserve[h, t] <= hydrogens[h].fuel_cell.max_power_kw * m.fc_on[h, t] - m.fc_power[h, t],
    )
    model.fc_reserve_h2 = Constraint(
        model.H,
        model.T,
        rule=lambda m, h, t: m.fc_reserve[h, t] * 0.5 * hydrogens[h].fuel_cell.kg_h2_per_kwh
        <= m.h2_level[h, t] - hydrogens[h].tank.min_level_fraction * hydrogens[h].tank.capacity_kg,
    )

    def h2_terminal_rule(m: ConcreteModel, h: str) -> Any:
        tank = hydrogens[h].tank
        target_kg: float | None = None
        if guidance and h in guidance.hydrogen_terminal_kg:
            target_kg = guidance.hydrogen_terminal_kg[h]
        elif tank.terminal_level_fraction is not None:
            target_kg = tank.terminal_level_fraction * tank.capacity_kg
        if target_kg is None:
            return Constraint.Skip
        min_kg = tank.min_level_fraction * tank.capacity_kg
        max_kg = tank.max_level_fraction * tank.capacity_kg
        clamped = min(max_kg, max(min_kg, target_kg))
        return m.h2_level[h, horizon.steps - 1] - clamped == m.h2_term_pos[h] - m.h2_term_neg[h]

    model.h2_terminal = Constraint(model.H, rule=h2_terminal_rule)

    # ==========================
    # 6. 分级柔性/可平移负荷约束
    # ==========================
    model.flexible_load_min = Constraint(model.F, model.T, rule=lambda m, f, t: m.flex_power[f, t] >= flex_loads[f].min_kw)
    model.flexible_load_max = Constraint(model.F, model.T, rule=lambda m, f, t: m.flex_power[f, t] <= flex_loads[f].max_kw)

    def flex_dev_rule(m: ConcreteModel, f: str, t: int) -> Any:
        fl = flex_loads[f]
        nominal = fl.nominal_kw if fl.nominal_kw is not None else 0.5 * (fl.min_kw + fl.max_kw)
        return m.flex_power[f, t] - nominal == m.flex_dev_pos[f, t] - m.flex_dev_neg[f, t]

    model.flex_deviation = Constraint(model.F, model.T, rule=flex_dev_rule)

    horizon_hours = horizon.steps * dt
    for flex in case.flexible_loads:
        if flex.shiftable_energy_kwh > 0:
            raw_target = flex.shiftable_energy_kwh * horizon_hours / 24.0
            min_possible = flex.min_kw * horizon_hours
            max_possible = flex.max_kw * horizon_hours
            tol = flex.energy_tolerance_fraction
            low = max(min_possible, raw_target * (1.0 - tol))
            high = min(max_possible, raw_target * (1.0 + tol))
            if low > high:
                mid = min(max_possible, max(min_possible, raw_target))
                low = high = mid
            energy_expr = sum(model.flex_power[flex.id, t] * dt for t in model.T)
            if abs(high - low) < 1e-6:
                setattr(model, f"flex_energy_{flex.id}", Constraint(expr=energy_expr == low))
            else:
                setattr(model, f"flex_energy_min_{flex.id}", Constraint(expr=energy_expr >= low))
                setattr(model, f"flex_energy_max_{flex.id}", Constraint(expr=energy_expr <= high))

    # ==========================
    # 7. 联络线（孤岛默认 0）与电网安全约束
    # ==========================
    if case.grid.islanded:
        model.grid_import_limit = Constraint(model.T, rule=lambda m, t: m.grid_import[t] == 0.0)
        model.grid_export_limit = Constraint(model.T, rule=lambda m, t: m.grid_export[t] == 0.0)
    else:
        model.grid_import_limit = Constraint(model.T, rule=lambda m, t: m.grid_import[t] <= case.grid.import_limit_kw * m.grid_import_mode[t])
        model.grid_export_limit = Constraint(model.T, rule=lambda m, t: m.grid_export[t] <= case.grid.export_limit_kw * (1 - m.grid_import_mode[t]))

    # 7.1 动态旋转备用（覆盖负荷波动 + 风电波动 + 光伏波动）
    def reserve_required_rule(m: ConcreteModel, t: int) -> Any:
        load_req = forecast["demand_kw"][t] * case.security.load_reserve_fraction
        wind_req = sum(
            m.renewable_dispatch[r, t] * max(case.security.wind_reserve_fraction, renewables[r].forecast_uncertainty_fraction)
            for r in m.R
            if renewables[r].kind == "wind"
        )
        pv_req = sum(
            m.renewable_dispatch[r, t] * max(case.security.pv_reserve_fraction, renewables[r].forecast_uncertainty_fraction)
            for r in m.R
            if renewables[r].kind == "pv"
        )
        return m.reserve_required[t] == load_req + wind_req + pv_req

    model.reserve_required_def = Constraint(model.T, rule=reserve_required_rule)

    def reserve_rule(m: ConcreteModel, t: int) -> Any:
        gen_res = sum(generators[g].max_power_kw * m.unit_on[g, t] - m.power[g, t] for g in m.G)
        bat_res = sum(m.battery_reserve[b, t] for b in m.B)
        fc_res = sum(m.fc_reserve[h, t] for h in m.H)
        grid_res = 0.0 if case.grid.islanded else (case.grid.import_limit_kw - m.grid_import[t])
        return m.reserve[t] == gen_res + bat_res + fc_res + grid_res

    model.reserve_definition = Constraint(model.T, rule=reserve_rule)
    model.reserve_requirement = Constraint(
        model.T, rule=lambda m, t: m.reserve[t] + m.reserve_shortfall[t] >= m.reserve_required[t]
    )

    # 7.2 构网型电源在线容量支撑约束（保障孤岛电压与频率惯量稳定）
    bat_gf_const = sum(batteries[b].max_discharge_kw for b in model.B if batteries[b].grid_forming) + float(grid_forming_bat_bonus_kw)

    def grid_forming_ratio_rule(m: ConcreteModel, t: int) -> Any:
        gf_online = (
            sum(generators[g].max_power_kw * m.unit_on[g, t] for g in m.G if generators[g].grid_forming)
            + bat_gf_const
            + sum(hydrogens[h].fuel_cell.max_power_kw * m.fc_on[h, t] for h in m.H if hydrogens[h].fuel_cell.grid_forming)
        )
        total_load = forecast["demand_kw"][t] + sum(m.flex_power[f, t] for f in m.F)
        return gf_online + m.grid_forming_shortfall[t] >= case.security.min_grid_forming_ratio * total_load

    def grid_forming_min_rule(m: ConcreteModel, t: int) -> Any:
        gf_online = (
            sum(generators[g].max_power_kw * m.unit_on[g, t] for g in m.G if generators[g].grid_forming)
            + bat_gf_const
            + sum(hydrogens[h].fuel_cell.max_power_kw * m.fc_on[h, t] for h in m.H if hydrogens[h].fuel_cell.grid_forming)
        )
        return gf_online + m.grid_forming_shortfall[t] >= case.security.min_grid_forming_kw

    model.grid_forming_ratio_req = Constraint(model.T, rule=grid_forming_ratio_rule)
    model.grid_forming_min_req = Constraint(model.T, rule=grid_forming_min_rule)

    # 7.3 应急失负荷安全上限
    model.lost_load_limit = Constraint(
        model.T, rule=lambda m, t: m.lost_load[t] <= forecast["demand_kw"][t] * case.security.max_lost_load_fraction
    )

    # 7.4 全站实时有功功率平衡
    def power_balance_rule(m: ConcreteModel, t: int) -> Any:
        diesel_gen = sum(m.power[g, t] for g in m.G)
        ren_gen = sum(m.renewable_dispatch[r, t] for r in m.R)
        bat_net = sum(m.discharge[b, t] - m.charge[b, t] for b in m.B)
        h2_net = sum(m.fc_power[h, t] - m.ely_power[h, t] for h in m.H)
        flex_load = sum(m.flex_power[f, t] for f in m.F)
        return (
            diesel_gen + ren_gen + bat_net + h2_net + m.grid_import[t] + m.lost_load[t]
            == forecast["demand_kw"][t] + flex_load + m.grid_export[t]
        )

    model.power_balance = Constraint(model.T, rule=power_balance_rule)

    # ==========================
    # 8. 上级调度基线与储能 SOC 轨迹偏差跟踪（周前→日前 / 日前→日内衔接）
    # ==========================
    baseline_deviation = None
    if effective_baseline:
        baseline_deviation = Var(model.G, model.T, domain=NonNegativeReals)
        model.baseline_deviation = baseline_deviation

        def _base_val(g: str, t: int) -> float:
            series = effective_baseline.get(g)
            if not series:
                return 0.0
            return float(series[min(t, len(series) - 1)])

        model.baseline_upper = Constraint(model.G, model.T, rule=lambda m, g, t: m.baseline_deviation[g, t] >= m.power[g, t] - _base_val(g, t))
        model.baseline_lower = Constraint(model.G, model.T, rule=lambda m, g, t: m.baseline_deviation[g, t] >= _base_val(g, t) - m.power[g, t])

    bat_soc_traj_pos = None
    bat_soc_traj_neg = None
    if guidance and guidance.battery_soc_trajectory and batteries:
        bat_soc_traj_pos = Var(model.B, model.T, domain=NonNegativeReals)
        bat_soc_traj_neg = Var(model.B, model.T, domain=NonNegativeReals)
        model.bat_soc_traj_pos = bat_soc_traj_pos
        model.bat_soc_traj_neg = bat_soc_traj_neg

        def _bat_soc_traj_rule(m: ConcreteModel, b: str, t: int) -> Any:
            series = guidance.battery_soc_trajectory.get(b)
            if not series:
                return Constraint.Skip
            bat = batteries[b]
            ref_frac = min(bat.max_soc, max(bat.min_soc, float(series[min(t, len(series) - 1)])))
            ref_kwh = ref_frac * bat.capacity_kwh
            return m.soc[b, t] - ref_kwh == m.bat_soc_traj_pos[b, t] - m.bat_soc_traj_neg[b, t]

        model.bat_soc_trajectory_link = Constraint(model.B, model.T, rule=_bat_soc_traj_rule)

    bat_pow_dev = None
    if guidance and guidance.battery_power_baseline_kw and batteries:
        bat_pow_dev = Var(model.B, model.T, domain=NonNegativeReals)
        model.bat_pow_dev = bat_pow_dev

        def _bat_pow_ref(b: str, t: int) -> float:
            series = guidance.battery_power_baseline_kw.get(b)
            if not series:
                return 0.0
            return float(series[min(t, len(series) - 1)])

        model.bat_pow_dev_upper = Constraint(
            model.B,
            model.T,
            rule=lambda m, b, t: Constraint.Skip
            if b not in guidance.battery_power_baseline_kw
            else m.bat_pow_dev[b, t] >= (m.discharge[b, t] - m.charge[b, t]) - _bat_pow_ref(b, t),
        )
        model.bat_pow_dev_lower = Constraint(
            model.B,
            model.T,
            rule=lambda m, b, t: Constraint.Skip
            if b not in guidance.battery_power_baseline_kw
            else m.bat_pow_dev[b, t] >= _bat_pow_ref(b, t) - (m.discharge[b, t] - m.charge[b, t]),
        )

    # ==========================
    # 9. 新能源优先与最小化柴油消耗综合目标函数
    # ==========================
    soc_w = guidance.battery_soc_weight if guidance else 5.0
    soc_traj_w = guidance.battery_trajectory_weight if guidance else 0.0
    bat_pow_w = guidance.battery_power_deviation_weight if guidance else 0.0
    h2_w = guidance.hydrogen_level_weight if guidance else 72.0
    dev_w = guidance.generator_deviation_weight if guidance else 0.25

    def objective_rule(m: ConcreteModel) -> Any:
        # 1) 柴油消耗成本 + 启停成本（极地高燃油综合成本，自然优先减少柴油发电）
        fuel_cost = sum(m.fuel_lph[g, t] * generators[g].fuel_price_per_liter * dt for g in m.G for t in m.T)
        dg_startup_cost = sum(
            generators[g].startup_cost * m.startup[g, t] + generators[g].shutdown_cost * m.shutdown[g, t]
            for g in m.G
            for t in m.T
        )
        # 2) 新能源弃电惩罚（高于储能与氢能边际损耗，严格驱动新能源优先消纳）
        curtail_cost = sum(
            max(renewables[r].curtailment_cost_per_kwh, case.security.renewable_curtailment_penalty)
            * m.renewable_curtailment[r, t]
            * dt
            for r in m.R
            for t in m.T
        )
        # 3) 储能循环退化成本与氢能运维/启停成本
        storage_cost = sum(
            batteries[b].degradation_cost_per_kwh * (m.charge[b, t] + m.discharge[b, t]) * dt
            for b in m.B
            for t in m.T
        )
        h2_cost = sum(
            hydrogens[h].electrolyzer.om_cost_per_kwh * m.ely_power[h, t] * dt
            + hydrogens[h].electrolyzer.startup_cost * m.ely_startup[h, t]
            + hydrogens[h].fuel_cell.om_cost_per_kwh * m.fc_power[h, t] * dt
            + hydrogens[h].fuel_cell.startup_cost * m.fc_startup[h, t]
            for h in m.H
            for t in m.T
        )
        # 4) 柔性负荷调节平滑成本
        flex_cost = sum(
            flex_loads[f].adjustment_cost_per_kwh * (m.flex_dev_pos[f, t] + m.flex_dev_neg[f, t]) * dt
            for f in m.F
            for t in m.T
        )
        # 5) 联络线购售电成本（孤岛模式下为 0）
        grid_cost = (
            0.0
            if case.grid.islanded
            else sum(
                case.grid.import_price_per_kwh * m.grid_import[t] * dt
                - case.grid.export_price_per_kwh * m.grid_export[t] * dt
                for t in m.T
            )
        )
        # 6) 跨层末态储氢与储能引导（欠储惩罚高，超额储存绿氢/绿电施以极低权重，鼓励多消纳新能源）
        terminal_cost = sum(soc_w * m.bat_term_neg[b] + 0.15 * soc_w * m.bat_term_pos[b] for b in m.B) + sum(
            h2_w * m.h2_term_neg[h] + 0.10 * h2_w * m.h2_term_pos[h] for h in m.H
        )
        # 7) 上级计划基线与储能 SOC 轨迹偏离惩罚
        deviation_cost = 0.0 if baseline_deviation is None else sum(dev_w * m.baseline_deviation[g, t] * dt for g in m.G for t in m.T)
        if bat_soc_traj_pos is not None and soc_traj_w > 0:
            deviation_cost += sum(
                soc_traj_w * (m.bat_soc_traj_pos[b, t] + m.bat_soc_traj_neg[b, t]) * dt
                for b in m.B
                for t in m.T
            )
        if bat_pow_dev is not None and bat_pow_w > 0:
            deviation_cost += sum(bat_pow_w * m.bat_pow_dev[b, t] * dt for b in m.B for t in m.T)
        # 8) 电网安全硬指标超高罚项（失负荷、旋转备用缺口、构网支撑缺口）
        safety_cost = sum(
            case.security.lost_load_penalty * m.lost_load[t] * dt
            + 5000.0 * m.reserve_shortfall[t] * dt
            + 8000.0 * m.grid_forming_shortfall[t] * dt
            for t in m.T
        )
        return (
            fuel_cost
            + dg_startup_cost
            + curtail_cost
            + storage_cost
            + h2_cost
            + flex_cost
            + grid_cost
            + terminal_cost
            + deviation_cost
            + safety_cost
        )

    model.objective = Objective(rule=objective_rule, sense=minimize)
    return model
