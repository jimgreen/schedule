from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_health_and_solver_catalog():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    payload = client.get("/api/solver").json()
    assert {"cplex", "highs", "cbc"}.issubset(payload)


def test_default_case_runtime_state_and_control():
    case_resp = client.get("/api/case")
    assert case_resp.status_code == 200
    case_body = case_resp.json()
    assert case_body["grid"]["islanded"] is True
    assert len(case_body["hydrogen_systems"]) >= 1

    rt_resp = client.get("/api/runtime-state")
    assert rt_resp.status_code == 200
    assert "hydrogen_level_kg" in rt_resp.json()

    state = client.get("/api/control").json()
    assert state["auto_hourly_enabled"] is True


def test_unknown_solver_returns_milp_error():
    response = client.post("/api/hourly-plan/solve", json={"solver": "missing-solver"})
    assert response.status_code == 422
    assert "MILP" in response.json()["detail"]


def test_dashboard_snapshot_portal_screen_and_console_routes():
    snap = client.get("/api/dashboard/snapshot")
    assert snap.status_code == 200
    body = snap.json()
    assert {"case", "runtime_state", "control", "solvers", "plans"}.issubset(body)
    assert {"weekly", "daily", "hourly"}.issubset(body["plans"])

    for path in ("/", "/screen", "/screen/system", "/screen/weekly", "/screen/daily", "/screen/intraday"):
        resp = client.get(path)
        assert resp.status_code == 200
        assert "portal-sidebar" in resp.text
        assert "sys-topo-svg" in resp.text

    console = client.get("/console")
    assert console.status_code == 200
    assert "confirm-modal" in console.text

    assert client.get("/screen/unknown").status_code == 404
