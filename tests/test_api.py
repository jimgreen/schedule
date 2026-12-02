from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_health_and_solver_catalog():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    payload = client.get("/api/solver").json()
    assert {"cplex", "highs", "cbc"}.issubset(payload)


def test_default_case_runtime_state_and_control():
    # 先触发落库初始化（优先同步真实 devices.db），再验证纯只读数据库读取
    reset_resp = client.post("/api/case/reset")
    assert reset_resp.status_code == 200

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
    assert {"case", "runtime_state", "control", "solvers", "plans", "weather", "datasources"}.issubset(body)
    assert {"weekly", "daily", "hourly"}.issubset(body["plans"])
    assert {"weekly", "daily", "hourly"}.issubset(body["weather"])
    assert {"model", "renewgen", "load", "weather", "schedule"}.issubset(body["datasources"])
    # 严格来源于数据库：若 weather.db 不存在，返回 null 绝不伪造内存数据
    if not body["datasources"]["weather"]["exists"]:
        assert body["weather"]["weekly"] is None
    else:
        assert len(body["weather"]["weekly"]["wind_speed_ms"]) == 168

    for path in ("/", "/screen", "/screen/system", "/screen/weekly", "/screen/daily", "/screen/intraday"):
        resp = client.get(path)
        assert resp.status_code == 200
        assert "portal-sidebar" in resp.text
        assert "sys-topo-svg" in resp.text

    console = client.get("/console")
    assert console.status_code == 200
    assert "confirm-modal" in console.text

    assert client.get("/screen/unknown").status_code == 404


def test_module_subpage_routes_and_404():
    for module in ("weekly", "daily", "intraday"):
        for subpage in ("input", "run", "output", "logs"):
            resp = client.get(f"/{module}/{subpage}")
            assert resp.status_code == 200, f"路由 /{module}/{subpage} 应返回 200"
            assert f'data-module="{module}"' in resp.text
            assert f'data-page="{subpage}"' in resp.text
            assert "/static/shared/module-app.js" in resp.text
        # 旧 security 路由应兼容 307 重定向至整合后的 run（算法与安全）页
        redir = client.get(f"/{module}/security", follow_redirects=False)
        assert redir.status_code == 307
        assert redir.headers["location"] == f"/{module}/run"

    assert client.get("/weekly/unknown").status_code == 404
    assert client.get("/unknown/input").status_code == 404


def test_software_manual_view_and_downloads():
    view_resp = client.get("/manual")
    assert view_resp.status_code == 200
    for marker in ("软件使用说明书", "项目背景、设计目的与产品特征", "示例 8：", "项目总结", "/manual/download/html", "/manual/download/pdf"):
        assert marker in view_resp.text, f"说明书缺少关键章节: {marker}"

    dl_html = client.get("/manual/download/html")
    assert dl_html.status_code == 200
    assert "attachment" in dl_html.headers.get("content-disposition", "").lower()
    assert dl_html.text.count("data:image/png;base64,") == 12
    assert dl_html.text.count("data:image/jpeg;base64,") == 31

    dl_pdf = client.get("/manual/download/pdf")
    assert dl_pdf.status_code == 200
    assert "application/pdf" in dl_pdf.headers.get("content-type", "")
    assert "attachment" in dl_pdf.headers.get("content-disposition", "").lower()
    assert dl_pdf.content.startswith(b"%PDF-")

