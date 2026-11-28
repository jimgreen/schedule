from __future__ import annotations

import time
from pathlib import Path

from fastapi.testclient import TestClient

from api import routes as api_routes
from api.main import app
from common.module_modes import compare_module_modes, execute_module_mode
from common.sample_data import default_case
from common.schemas import H2_LHV_KWH_PER_KG, ModuleName
from common.store import ScheduleStore
from daily_plan.planner import DailyPlanner


def test_hydrogen_efficiency_sync_and_min_up_hours_constraint():
    """验证电解制氢与燃料电池效率双向换算及最小连续开机时间（小时）MILP 约束真实生效。"""
    case = default_case()
    hs = case.hydrogen_systems[0]
    hs.electrolyzer.efficiency = 0.70
    hs.electrolyzer = hs.electrolyzer.model_validate(hs.electrolyzer.model_dump())
    assert abs(hs.electrolyzer.kwh_per_kg_h2 - H2_LHV_KWH_PER_KG / 0.70) < 0.05

    hs.fuel_cell.efficiency = 0.55
    hs.fuel_cell = hs.fuel_cell.model_validate(hs.fuel_cell.model_dump())
    assert abs(hs.fuel_cell.kg_h2_per_kwh - 1.0 / (0.55 * H2_LHV_KWH_PER_KG)) < 0.001

    # 设置电解制氢与燃料电池最小开机时间为 1.0 小时（日前 15min 步长对应 4 步）
    hs.electrolyzer.min_up_hours = 1.0
    hs.fuel_cell.min_up_hours = 1.0
    assert hs.electrolyzer.effective_min_up_steps(15) == 4
    assert hs.fuel_cell.effective_min_up_steps(15) == 4

    plan = DailyPlanner(case).run()
    assert plan.status == "solved"
    assert plan.security_report.passed

    # 检验电解槽与燃料电池在窗口内部每次开机后的连续运行时长满足 min_up_steps=4
    for key in ("electrolyzer_on", "fuel_cell_on"):
        seq = [int(row["hydrogen"][hs.id][key]) for row in plan.dispatch]
        i = 0
        while i < len(seq):
            if seq[i] == 1:
                j = i
                while j < len(seq) and seq[j] == 1:
                    j += 1
                # 若未截断至窗口末端，则连续开机步数必须 >= 4
                if j < len(seq):
                    assert (j - i) >= 4, f"{key} 连续运行 {j - i} 步小于最小开机 4 步"
                i = j
            else:
                i += 1


def test_battery_max_daily_cycles_constraint():
    """验证储能日动作次数（max_daily_cycles）在 MILP 中真实约束日循环吞吐量。"""
    case = default_case()
    bat = case.batteries[0]
    bat.max_daily_cycles = 0.5
    plan = DailyPlanner(case).run()
    assert plan.status == "solved"

    usable_kwh = (bat.max_soc - bat.min_soc) * bat.capacity_kwh
    dt = plan.interval_minutes / 60.0
    throughput = 0.5 * sum(
        bat.charge_efficiency * row["batteries"][bat.id]["charge_kw"] * dt
        + row["batteries"][bat.id]["discharge_kw"] * dt / bat.discharge_efficiency
        for row in plan.dispatch
    )
    assert throughput <= bat.max_daily_cycles * usable_kwh + 0.5


def test_three_tier_coordination_outputs_and_realtime_logs(tmp_path: Path):
    """验证周前→日前→日内三层严格衔接、全部电/氢输出曲线、运行成本核算与 6 阶段实时日志。"""
    store = ScheduleStore(tmp_path / "coord_test.db")
    store.save_case(default_case())

    # 1. 运行周前
    wk_run = execute_module_mode(store, ModuleName.weekly, "green_h2_priority")
    assert wk_run.status == "solved"
    em_w = wk_run.energy_metrics
    assert em_w.total_load_kwh > 0
    assert em_w.total_renewable_used_kwh > 0
    assert em_w.operating_cost_cny >= em_w.fuel_cost_cny >= 0

    # 检查氢能 5 曲线字段齐全
    h2_row = next(iter(wk_run.dispatch[0]["hydrogen"].values()))
    for fld in ("electrolyzer_kw", "h2_prod_rate_kg_h", "fuel_cell_kw", "h2_cons_rate_kg_h", "level_kg"):
        assert fld in h2_row

    # 2. 运行日前（D2，严格衔接周前运行结果）
    dy_mode = store.get_module_mode("daily", "green_h2_priority")
    if dy_mode is None:
        from common.module_modes import ensure_module_modes
        ensure_module_modes(store, ModuleName.daily)
        dy_mode = store.get_module_mode("daily", "green_h2_priority")
    assert dy_mode is not None
    dy_mode.algo_params["day_index"] = 1
    dy_mode.algo_params["use_weekly_guidance"] = True
    dy_mode.algo_params["parent_mode_id"] = "green_h2_priority"
    store.save_module_mode(dy_mode)

    dy_run = execute_module_mode(store, ModuleName.daily, "green_h2_priority")
    assert dy_run.status == "solved"
    assert dy_run.parent_run_id == wk_run.run_id
    assert dy_run.parent_module == "weekly"
    assert dy_run.coordination_metrics.get("linked") is True
    assert len(dy_run.coordination_metrics.get("ref_soc_pct", [])) == 96

    # 3. 运行日内（从 T8 步起，衔接日前初态、SOC 走廊与当日剩余动作配额）
    from common.module_modes import ensure_module_modes
    ensure_module_modes(store, ModuleName.intraday)
    id_mode = store.get_module_mode("intraday", "green_h2_priority")
    assert id_mode is not None
    id_mode.algo_params["start_step"] = 8
    id_mode.algo_params["use_daily_guidance"] = True
    id_mode.algo_params["parent_mode_id"] = "green_h2_priority"
    store.save_module_mode(id_mode)

    id_run = execute_module_mode(store, ModuleName.intraday, "green_h2_priority")
    assert id_run.status == "solved"
    assert id_run.parent_run_id == dy_run.run_id
    assert id_run.parent_module == "daily"
    assert id_run.coordination_metrics.get("linked") is True
    assert len(id_run.coordination_metrics.get("ref_soc_pct", [])) == 16
    assert id_run.coordination_metrics.get("remaining_cycles")

    # 4. 验证对比接口包含全部 12+ 条电氢输出曲线与运行成本
    cmp_res = compare_module_modes(store, ModuleName.daily, mode_ids=["green_h2_priority"])
    assert cmp_res["items"][0]["operating_cost_cny"] >= 0
    s_map = cmp_res["series"]["green_h2_priority"]
    for key in (
        "wind_kw", "pv_kw", "renewable_kw", "diesel_kw", "battery_net_kw", "load_kw",
        "soc_pct", "electrolyzer_kw", "h2_prod_kg_h", "fuel_cell_kw", "h2_cons_kg_h", "h2_kg",
    ):
        assert len(s_map[key]) == 96

    # 5. 验证 6 阶段实时计算过程日志与 after_id 增量查询
    logs = store.list_module_logs("daily", mode_id="green_h2_priority", limit=50)
    msgs = "\n".join(item.message for item in logs)
    for tag in ("[1/6]", "[2/6]", "[3/6]", "[4/6]", "[5/6]", "[6/6]"):
        assert tag in msgs
    oldest_id = min(item.id for item in logs)
    inc = store.list_module_logs("daily", mode_id="green_h2_priority", after_id=oldest_id)
    assert len(inc) >= 4
    assert all(item.id > oldest_id for item in inc)


def test_async_run_endpoint_and_logs_api(tmp_path: Path, monkeypatch):
    """验证异步启动计算接口 /run-async、任务状态接口与增量日志查询接口。"""
    test_store = ScheduleStore(tmp_path / "async_api.db")
    test_store.save_case(default_case())
    monkeypatch.setattr(api_routes, "store", test_store)

    client = TestClient(app)
    resp = client.post("/api/modules/intraday/modes/green_h2_priority/run-async")
    assert resp.status_code == 200
    job = resp.json()
    assert job["status"] in ("running", "completed")

    # 轮询任务完成（日内 16 步求解极快，通常 < 1s）
    for _ in range(40):
        st_resp = client.get(f"/api/modules/intraday/jobs/{job['job_id']}")
        assert st_resp.status_code == 200
        info = st_resp.json()
        if info["status"] in ("completed", "failed"):
            assert info["status"] == "completed", info.get("error")
            assert info["run_id"]
            break
        time.sleep(0.15)
    else:
        raise AssertionError("异步日内计算超时未完成")

    logs_resp = client.get("/api/modules/intraday/logs?mode_id=green_h2_priority&after_id=0")
    assert logs_resp.status_code == 200
    events = [item["event"] for item in logs_resp.json()["logs"]]
    assert "run_started" in events
    assert "model_built" in events
    assert "run_completed" in events
