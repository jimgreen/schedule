from __future__ import annotations

import json
from typing import Any

from fastapi.testclient import TestClient

from api import routes
from api.main import app
from common.sample_data import default_case
from common.store import ScheduleStore

MCP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}

HIGH_RISK_TOOLS = {
    "schedule_mode_reset",
    "schedule_mode_delete",
    "schedule_model_sync_from_db",
    "schedule_case_sync_to_modules",
    "schedule_control_module",
}


def _rpc(client: TestClient, endpoint: str, method: str, params: dict[str, Any] | None = None, req_id: int = 1) -> dict[str, Any]:
    payload: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        payload["params"] = params
    resp = client.post(endpoint, json=payload, headers=MCP_HEADERS, follow_redirects=False)
    assert resp.status_code == 200, f"{endpoint} {method} -> HTTP {resp.status_code}: {resp.text[:300]}"
    body = resp.json()
    assert "error" not in body, f"JSON-RPC error on {method}: {body['error']}"
    return body["result"]


def _call_tool(client: TestClient, endpoint: str, name: str, arguments: dict[str, Any] | None = None, req_id: int = 10) -> dict[str, Any]:
    res = _rpc(client, endpoint, "tools/call", {"name": name, "arguments": arguments or {}}, req_id=req_id)
    assert res.get("isError") is not True, f"Tool {name} returned isError: {res}"
    if "structuredContent" in res and isinstance(res["structuredContent"], dict):
        return res["structuredContent"]
    text = "".join(item.get("text", "") for item in res.get("content", []) if item.get("type") == "text")
    return json.loads(text)


def test_mcp_streamable_http_protocol_metadata_and_safety_annotations():
    """验证 /mcp 与 /api/mcp 均原生支持 Streamable HTTP、统一模块前缀命名及高危控机安全标注。"""
    with TestClient(app) as client:
        for ep in ("/mcp", "/api/mcp"):
            init_res = _rpc(
                client,
                ep,
                "initialize",
                {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest-mcp-client", "version": "1.0.0"},
                },
                req_id=1,
            )
            assert init_res["serverInfo"]["name"] == "qinling-microgrid-schedule"
            assert "tools" in init_res["capabilities"]
            assert "resources" in init_res["capabilities"]

            tools_res = _rpc(client, ep, "tools/list", {}, req_id=2)
            tools = tools_res["tools"]
            assert len(tools) >= 20
            by_name = {t["name"]: t for t in tools}

            # 1. 全部工具名必须带 schedule_ 模块前缀
            for name in by_name:
                assert name.startswith("schedule_"), f"工具缺少模块前缀: {name}"

            # 2. 只读工具必须标注 readOnlyHint=True & destructiveHint=False
            for ro_name in (
                "schedule_system_overview",
                "schedule_mode_list",
                "schedule_mode_compare",
                "schedule_rtdb_read",
                "schedule_runtime_logs_list",
                "schedule_runtime_logs_query",
                "schedule_runtime_log_retention_get",
            ):
                ann = by_name[ro_name]["annotations"]
                assert ann["readOnlyHint"] is True
                assert ann["destructiveHint"] is False
            assert by_name["schedule_runtime_log_retention_set"]["annotations"]["destructiveHint"] is True

            # 3. 高危写/控机类工具必须标注 destructiveHint=True、描述醒目提示且带 confirm 参数
            for hr_name in HIGH_RISK_TOOLS:
                tool = by_name[hr_name]
                assert tool["annotations"]["destructiveHint"] is True, f"{hr_name} 缺少 destructiveHint=True"
                assert "[高危" in tool["description"], f"{hr_name} 描述缺少 [高危...] 标注"
                assert "confirm" in tool["inputSchema"]["properties"], f"{hr_name} 缺少 confirm 安全门禁参数"

            # 4. Resources 与 Prompts 标准能力校验
            resources = _rpc(client, ep, "resources/list", {}, req_id=3)["resources"]
            uris = {r["uri"] for r in resources}
            assert {"schedule://overview", "schedule://station/model", "schedule://station/runtime", "schedule://datasources/status"} <= uris

            overview_res = _rpc(client, ep, "resources/read", {"uri": "schedule://overview"}, req_id=4)
            overview_json = json.loads(overview_res["contents"][0]["text"])
            assert "plans" in overview_json and "evaluations" in overview_json

            prompts = _rpc(client, ep, "prompts/list", {}, req_id=5)["prompts"]
            p_names = {p["name"] for p in prompts}
            assert {"schedule_daily_briefing", "schedule_extreme_weather_stress_test", "schedule_diesel_reduction_diagnosis"} <= p_names


def test_mcp_tools_end_to_end_milp_and_high_risk_confirm_gate(tmp_path):
    """在隔离临时库上端到端验证 MCP 克隆调参、MILP 求解、横向对比与高危控机 confirm 门禁。"""
    orig_store = routes.store
    routes.store = ScheduleStore(tmp_path / "mcp_e2e.db")
    routes.store.save_case(default_case())
    try:
        with TestClient(app) as client:
            # 1. 只读总览与模式清单
            ov = _call_tool(client, "/api/mcp", "schedule_system_overview", req_id=10)
            assert ov["station"] is not None
            assert "highs" in ov["solvers"]

            # 2. 克隆隔离计算模式 → 缩放风电 0.85 → 运行严格 MILP → 横向对比
            cloned = _call_tool(
                client,
                "/mcp",
                "schedule_mode_clone",
                {
                    "module": "intraday",
                    "mode_id": "mcp_stress_test",
                    "name": "MCP 弱风压测",
                    "clone_from_mode_id": "green_h2_priority",
                },
                req_id=11,
            )
            assert cloned["status"] == "created"

            upd = _call_tool(
                client,
                "/mcp",
                "schedule_mode_update",
                {"module": "intraday", "mode_id": "mcp_stress_test", "wind_scale": 0.85},
                req_id=12,
            )
            assert upd["status"] == "updated"

            run_res = _call_tool(
                client,
                "/mcp",
                "schedule_mode_run",
                {"module": "intraday", "mode_id": "mcp_stress_test"},
                req_id=13,
            )
            assert run_res["status"] == "solved"
            assert run_res["security_passed"] is True

            cmp_res = _call_tool(
                client,
                "/api/mcp",
                "schedule_mode_compare",
                {"module": "intraday", "mode_ids": ["mcp_stress_test"]},
                req_id=14,
            )
            assert cmp_res["module"] == "intraday"
            assert len(cmp_res["items"]) >= 1
            assert "evaluation_summary" in cmp_res

            # 3. 高危控机门禁校验：未显式 confirm=True 时必须阻断
            blocked = _call_tool(
                client,
                "/mcp",
                "schedule_control_module",
                {"module": "intraday", "action": "pause"},
                req_id=15,
            )
            assert blocked["status"] == "confirmation_required"
            st_before = _call_tool(client, "/mcp", "schedule_control_status", {"module": "intraday"}, req_id=16)
            assert st_before["auto_enabled"] is True

            # 显式传入 confirm=True 后允许执行暂停并恢复
            paused = _call_tool(
                client,
                "/mcp",
                "schedule_control_module",
                {"module": "intraday", "action": "pause", "confirm": True},
                req_id=17,
            )
            assert paused["auto_enabled"] is False

            resumed = _call_tool(
                client,
                "/mcp",
                "schedule_control_module",
                {"module": "intraday", "action": "resume", "confirm": True},
                req_id=18,
            )
            assert resumed["auto_enabled"] is True

            # 4. 高危删除门禁校验
            del_blocked = _call_tool(
                client,
                "/mcp",
                "schedule_mode_delete",
                {"module": "intraday", "mode_id": "mcp_stress_test"},
                req_id=19,
            )
            assert del_blocked["status"] == "confirmation_required"
            del_ok = _call_tool(
                client,
                "/mcp",
                "schedule_mode_delete",
                {"module": "intraday", "mode_id": "mcp_stress_test", "confirm": True},
                req_id=20,
            )
            assert del_ok["deleted"] is True
            assert del_ok["mode_id"] == "mcp_stress_test"

            # 5. RTDB 表目录与宽表读取校验
            rtdb_meta = _call_tool(client, "/api/mcp", "schedule_rtdb_tables", {"db": "schedule"}, req_id=21)
            assert rtdb_meta["exists"] is True
            rtdb_rows = _call_tool(
                client,
                "/api/mcp",
                "schedule_rtdb_read",
                {"db": "schedule", "table": "schedule_dispatch_intervals", "limit": 5},
                req_id=22,
            )
            assert rtdb_rows["count"] >= 1
    finally:
        routes.store = orig_store


def test_mcp_runtime_log_tools_end_to_end(tmp_path):
    """在隔离临时日志目录上验证 Schedule 按天运行日志 4 个 MCP 工具的完整闭环。"""
    from datetime import date, timedelta
    from common import runtime_log as rlog_mod

    orig_logger = rlog_mod._GLOBAL_LOGGER
    try:
        log_dir = tmp_path / "schedule_logs"
        logger = rlog_mod.configure_runtime_logger(log_dir, module="schedule", env_prefix="SCHEDULE")
        today_str = date.today().isoformat()
        old_day = (date.today() - timedelta(days=40)).strftime("%Y%m%d")
        old_file = log_dir / f"schedule-runtime-{old_day}.log"
        old_file.write_text("2025-01-01 00:00:00.000 [INFO] [sys] [old] expired schedule log\n", encoding="utf-8")

        logger.log("INFO", "milp", "solve_ok", "weekly MILP solved")
        logger.log("WARNING", "rtdb", "stale_data", "forecast stale warning")
        logger.log("ERROR", "solver", "infeasible", "solver error keyword_sched")

        with TestClient(app) as client:
            listed = _call_tool(
                client,
                "/mcp",
                "schedule_runtime_logs_list",
                {"date": today_str, "filename": "schedule"},
                req_id=101,
            )
            assert len(listed["files"]) == 1
            today_fname = listed["files"][0]["name"]

            queried = _call_tool(
                client,
                "/api/mcp",
                "schedule_runtime_logs_query",
                {"date": today_str, "filename": today_fname, "keyword": "keyword_sched", "level": "ERROR", "limit": 20},
                req_id=102,
            )
            assert queried["matched_lines"] == 1
            assert queried["items"][0]["level"] == "ERROR"

            warn_res = _call_tool(
                client,
                "/mcp",
                "schedule_runtime_logs_query",
                {"level": "WARNING", "limit": 10},
                req_id=103,
            )
            assert warn_res["matched_lines"] == 1
            assert warn_res["items"][0]["level"] == "WARNING"

            # 非法保留天数与路径穿越必须报错
            bad_ret = _rpc(
                client,
                "/mcp",
                "tools/call",
                {"name": "schedule_runtime_log_retention_set", "arguments": {"retention_days": 0}},
                req_id=104,
            )
            assert bad_ret.get("isError") is True
            bad_file = _rpc(
                client,
                "/mcp",
                "tools/call",
                {"name": "schedule_runtime_logs_query", "arguments": {"filename": "../escape.log"}},
                req_id=105,
            )
            assert bad_file.get("isError") is True

            cfg = _call_tool(client, "/mcp", "schedule_runtime_log_retention_get", {}, req_id=106)
            assert cfg["retention_days"] == 90

            updated = _call_tool(
                client,
                "/mcp",
                "schedule_runtime_log_retention_set",
                {"retention_days": 10},
                req_id=107,
            )
            assert updated["retention_days"] == 10
            assert updated["removed_files"] == 1
            assert not old_file.exists()

            cfg2 = _call_tool(client, "/mcp", "schedule_runtime_log_retention_get", {}, req_id=108)
            assert cfg2["retention_days"] == 10
    finally:
        rlog_mod._GLOBAL_LOGGER = orig_logger
