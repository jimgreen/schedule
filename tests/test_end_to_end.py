from fastapi.testclient import TestClient

from api.main import app


def test_all_plans_and_rolling_simulation_end_to_end():
    client = TestClient(app)
    # 1. 重置为秦岭站默认算例
    assert client.post("/api/case/reset").status_code == 200

    # 2. 三层联动求解
    cascade_resp = client.post("/api/cascade/solve", json={"solver": "highs", "mip_gap": 0.02, "day_index": 0})
    assert cascade_resp.status_code == 200
    cascade = cascade_resp.json()
    for kind in ("weekly", "daily", "hourly"):
        body = cascade[kind]
        assert body["status"] == "solved"
        assert body["security_report"]["passed"] is True
        assert body["fuel_summary"]["total_liters"] >= 0
        assert len(body["fuel_summary"]["interval_liters"]) == body["horizon_steps"]
        assert body["energy_metrics"]["renewable_utilization_pct"] > 80.0
    assert cascade["daily"]["parent_plan_id"] == cascade["weekly"]["plan_id"]
    assert cascade["hourly"]["parent_plan_id"] == cascade["daily"]["plan_id"]

    # 3. 日内别名接口与多步滚动闭环仿真
    alias_resp = client.post("/api/intraday-plan/solve", json={"solver": "highs"})
    assert alias_resp.status_code == 200
    assert len(alias_resp.json()["executed_dispatch"]) == 1

    sim_resp = client.post(
        "/api/intraday-plan/simulate",
        json={"solver": "highs", "rolling_steps": 4, "wind_perturbation_pct": -0.15},
    )
    assert sim_resp.status_code == 200
    sim = sim_resp.json()
    assert sim["rolling_steps"] == 4
    assert len(sim["executed_trajectory"]) == 4
