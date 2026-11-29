from __future__ import annotations

from fastapi.testclient import TestClient

import api.routes as routes_mod
from api.main import app
from common.sample_data import default_case
from common.store import ScheduleStore


def _make_isolated_client(monkeypatch, tmp_path):
    """为测试挂载独立临时 SQLite 并写入测试电网模型，避免污染生产调度库。"""
    temp_store = ScheduleStore(tmp_path / "test_module_modes.db")
    temp_store.save_case(default_case())
    monkeypatch.setattr(routes_mod, "store", temp_store)
    return TestClient(app)


def test_three_modules_have_distinct_horizons_models_and_algo_params(monkeypatch, tmp_path):
    client = _make_isolated_client(monkeypatch, tmp_path)

    weekly = client.get("/api/modules/weekly/modes").json()
    daily = client.get("/api/modules/daily/modes").json()
    intraday = client.get("/api/modules/intraday/modes").json()

    assert weekly["horizon"]["steps"] == 168 and weekly["horizon"]["interval_minutes"] == 60
    assert daily["horizon"]["steps"] == 96 and daily["horizon"]["interval_minutes"] == 15
    assert intraday["horizon"]["steps"] == 16 and intraday["horizon"]["interval_minutes"] == 15

    assert len(weekly["modes"]) == 3
    assert len(daily["modes"]) == 3
    assert len(intraday["modes"]) == 3

    # 三模块各自拥有不同的专属算法参数字段
    w_keys = set(weekly["modes"][0]["algo_params"].keys())
    d_keys = set(daily["modes"][0]["algo_params"].keys())
    i_keys = set(intraday["modes"][0]["algo_params"].keys())

    assert {"terminal_h2_fraction", "terminal_h2_weight", "curtailment_penalty"}.issubset(w_keys)
    assert {"day_index", "use_weekly_guidance", "load_reserve_fraction", "min_grid_forming_ratio"}.issubset(d_keys)
    assert {"execution_mode", "rolling_steps", "wind_perturbation_pct", "use_daily_guidance"}.issubset(i_keys)
    assert w_keys != d_keys != i_keys

    # 输入曲线长度各自与模块步数严格一致
    assert len(weekly["modes"][0]["input_forecast"]["wind_kw"]) == 168
    assert len(daily["modes"][0]["input_forecast"]["wind_kw"]) == 96
    assert len(intraday["modes"][0]["input_forecast"]["wind_kw"]) == 16


def test_mode_strict_isolation_and_curve_validation(monkeypatch, tmp_path):
    client = _make_isolated_client(monkeypatch, tmp_path)

    modes = client.get("/api/modules/intraday/modes").json()["modes"]
    src_id = modes[0]["mode_id"]
    src_before = client.get(f"/api/modules/intraday/modes/{src_id}").json()["mode"]

    # 1. 新建克隆模式
    create_resp = client.post(
        "/api/modules/intraday/modes",
        json={
            "mode_id": "custom_drag_test",
            "name": "自定义拖拽测试模式",
            "description": "验证独享曲线与模型隔离",
            "clone_from_mode_id": src_id,
        },
    )
    assert create_resp.status_code == 200
    created = create_resp.json()
    assert created["mode_id"] == "custom_drag_test"

    # 2. 模拟用户在界面连续拖拽修改风电与负荷曲线，并调整独享模型柴油油价与算法参数
    edited_forecast = {
        "demand_kw": [round(v + 18.5, 2) for v in created["input_forecast"]["demand_kw"]],
        "wind_kw": [round(max(0.0, v * 0.72), 2) for v in created["input_forecast"]["wind_kw"]],
        "pv_kw": list(created["input_forecast"]["pv_kw"]),
    }
    edited_case = created["case_data"]
    edited_case["generators"][0]["fuel_price_per_liter"] = 22.5
    edited_algo = {
        **created["algo_params"],
        "wind_perturbation_pct": -0.25,
        "rolling_steps": 4,
    }

    upd = client.put(
        "/api/modules/intraday/modes/custom_drag_test",
        json={
            "input_forecast": edited_forecast,
            "case_data": edited_case,
            "algo_params": edited_algo,
        },
    )
    assert upd.status_code == 200
    updated_custom = upd.json()
    assert updated_custom["input_forecast"]["demand_kw"][0] == edited_forecast["demand_kw"][0]
    assert updated_custom["case_data"]["generators"][0]["fuel_price_per_liter"] == 22.5
    assert updated_custom["algo_params"]["wind_perturbation_pct"] == -0.25

    # 3. 断言源模式数据、模型与参数完全不受影响（严格隔离）
    src_after = client.get(f"/api/modules/intraday/modes/{src_id}").json()["mode"]
    assert src_after["input_forecast"] == src_before["input_forecast"]
    assert src_after["case_data"]["generators"][0]["fuel_price_per_liter"] == src_before["case_data"]["generators"][0]["fuel_price_per_liter"]
    assert src_after["algo_params"] == src_before["algo_params"]

    # 4. 非法曲线长度或负值应返回 422
    bad_len = client.put(
        "/api/modules/intraday/modes/custom_drag_test",
        json={"input_forecast": {"demand_kw": [100.0], "wind_kw": [50.0], "pv_kw": [10.0]}},
    )
    assert bad_len.status_code == 422

    bad_neg = client.put(
        "/api/modules/intraday/modes/custom_drag_test",
        json={
            "input_forecast": {
                "demand_kw": [-5.0] + edited_forecast["demand_kw"][1:],
                "wind_kw": edited_forecast["wind_kw"],
                "pv_kw": edited_forecast["pv_kw"],
            }
        },
    )
    assert bad_neg.status_code == 422

    # 5. 删除新建模式并验证日志留痕
    del_resp = client.delete("/api/modules/intraday/modes/custom_drag_test")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    logs = client.get("/api/modules/intraday/logs").json()["logs"]
    events = {entry["event"] for entry in logs}
    assert {"mode_created", "mode_updated", "mode_deleted"}.issubset(events)


def test_intraday_batch_run_compare_and_logs(monkeypatch, tmp_path):
    client = _make_isolated_client(monkeypatch, tmp_path)

    modes = client.get("/api/modules/intraday/modes").json()["modes"]
    mode_ids = [modes[0]["mode_id"], modes[2]["mode_id"]]

    # 批量运行两个隔离模式（常规跟踪滚动 vs 无氢储应急滚动对照）
    batch = client.post(
        "/api/modules/intraday/batch-run",
        json={"mode_ids": mode_ids},
    )
    assert batch.status_code == 200
    body = batch.json()
    assert len(body["runs"]) == 2
    assert all(r["status"] == "solved" for r in body["runs"])

    # 横向对比结果
    cmp_resp = client.post(
        "/api/modules/intraday/compare",
        json={"mode_ids": mode_ids, "baseline_mode_id": mode_ids[0]},
    )
    assert cmp_resp.status_code == 200
    cmp_data = cmp_resp.json()
    assert cmp_data["baseline_mode_id"] == mode_ids[0]
    assert len(cmp_data["items"]) == 2
    assert set(cmp_data["series"].keys()) == set(mode_ids)
    assert len(cmp_data["series"][mode_ids[0]]["diesel_kw"]) == 16

    # 基准模式的相对柴油差值应为 0
    by_id = {item["mode_id"]: item for item in cmp_data["items"]}
    assert by_id[mode_ids[0]]["delta_diesel_liters"] == 0.0

    # 运行记录与结构化日志均已入库
    runs = client.get("/api/modules/intraday/runs").json()["runs"]
    assert len(runs) >= 2
    logs = client.get("/api/modules/intraday/logs").json()["logs"]
    assert any(entry["event"] == "run_completed" for entry in logs)


def test_daily_mode_solve_with_custom_curve(monkeypatch, tmp_path):
    client = _make_isolated_client(monkeypatch, tmp_path)

    modes = client.get("/api/modules/daily/modes").json()["modes"]
    target_id = modes[0]["mode_id"]
    detail = client.get(f"/api/modules/daily/modes/{target_id}").json()["mode"]

    # 修改日前模式的前 12 个 15 分钟步长的光伏输入
    fc = detail["input_forecast"]
    fc["pv_kw"][:12] = [round(v + 25.0, 2) for v in fc["pv_kw"][:12]]
    upd = client.put(f"/api/modules/daily/modes/{target_id}", json={"input_forecast": fc})
    assert upd.status_code == 200

    run_resp = client.post(f"/api/modules/daily/modes/{target_id}/run")
    assert run_resp.status_code == 200
    rec = run_resp.json()
    assert rec["status"] == "solved"
    assert len(rec["dispatch"]) == 96
    assert rec["security_report"]["passed"] is True


def test_three_modules_independent_security_runtime_and_control(monkeypatch, tmp_path):
    """验证周前 / 日前 / 日内三层在安全参数、运行时初态与启停发布控制上完全独立存储与隔离。"""
    client = _make_isolated_client(monkeypatch, tmp_path)

    w_mode = client.get("/api/modules/weekly/modes").json()["modes"][0]
    d_mode = client.get("/api/modules/daily/modes").json()["modes"][0]
    i_mode = client.get("/api/modules/intraday/modes").json()["modes"][0]

    # 1. 单独修改周前安全与电网模式，验证日前与日内完全不受影响
    w_case = w_mode["case_data"]
    w_case["security"]["load_reserve_fraction"] = 0.27
    w_case["security"]["min_grid_forming_ratio"] = 0.55
    upd = client.put(f"/api/modules/weekly/modes/{w_mode['mode_id']}", json={"case_data": w_case})
    assert upd.status_code == 200

    d_after = client.get(f"/api/modules/daily/modes/{d_mode['mode_id']}").json()["mode"]["case_data"]
    i_after = client.get(f"/api/modules/intraday/modes/{i_mode['mode_id']}").json()["mode"]["case_data"]
    assert d_after["security"]["load_reserve_fraction"] != 0.27
    assert i_after["security"]["load_reserve_fraction"] != 0.27

    # 2. 单独重置日前某模式的运行时初态，验证接口正常返回且仅重置该模式
    rst = client.post(f"/api/modules/daily/modes/{d_mode['mode_id']}/runtime-state/reset")
    assert rst.status_code == 200
    assert rst.json()["step_index"] == 0

    # 3. 单独暂停周前自动执行，验证日前与日内控制状态依然保持开启
    p_resp = client.post("/api/modules/weekly/control/pause")
    assert p_resp.status_code == 200
    assert p_resp.json()["auto_enabled"] is False

    w_ctrl = client.get("/api/modules/weekly/control").json()
    d_ctrl = client.get("/api/modules/daily/control").json()
    i_ctrl = client.get("/api/modules/intraday/control").json()
    assert w_ctrl["auto_enabled"] is False
    assert d_ctrl["auto_enabled"] is True
    assert i_ctrl["auto_enabled"] is True

    # 恢复周前自动执行
    r_resp = client.post("/api/modules/weekly/control/resume")
    assert r_resp.status_code == 200
    assert r_resp.json()["auto_enabled"] is True

    # 4. 仪表盘快照应返回三层独立控制状态
    snap = client.get("/api/dashboard/snapshot").json()
    assert {"weekly", "daily", "intraday"}.issubset(snap.get("module_controls", {}))
