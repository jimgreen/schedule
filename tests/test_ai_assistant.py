"""DeepSeek + Agent Harness AI 助手端到端单元测试（Python 3.11 兼容）。"""

from __future__ import annotations

import importlib
import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi.testclient import TestClient

from ai_assistant.config import AIConfig
from ai_assistant.harness import AgentHarness
from ai_assistant.session_store import AISessionStore
from api import routes as api_routes
from api.main import app
from common.sample_data import default_case
from common.store import ScheduleStore

ai_router_mod = importlib.import_module("ai_assistant.router")


def _parse_sse(raw_text: str) -> list[tuple[str, dict[str, Any]]]:
    events: list[tuple[str, dict[str, Any]]] = []
    for block in raw_text.strip().split("\n\n"):
        if not block.strip():
            continue
        ev_name = "message"
        data_lines: list[str] = []
        for line in block.splitlines():
            if line.startswith("event:"):
                ev_name = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())
        if data_lines:
            events.append((ev_name, json.loads("\n".join(data_lines))))
    return events


def _setup_isolated_env(tmp_path, llm_streamer=None):
    orig_store = api_routes.store
    orig_harness = ai_router_mod.harness

    test_store = ScheduleStore(tmp_path / "schedule_ai.db")
    test_store.save_case(default_case())
    api_routes.store = test_store

    cfg_path = tmp_path / "ai_config.json"
    sess_store = AISessionStore(tmp_path / "ai_sessions.db")
    ai_router_mod.harness = AgentHarness(
        session_store=sess_store,
        config_path=cfg_path,
        llm_streamer=llm_streamer,
    )
    return orig_store, orig_harness, cfg_path


def test_ai_config_masking_and_tool_catalog(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    orig_store, orig_harness, _ = _setup_isolated_env(tmp_path)
    try:
        with TestClient(app) as client:
            # 1. 初始未配置状态
            r0 = client.get("/api/ai/config")
            assert r0.status_code == 200
            body0 = r0.json()
            assert body0["configured"] is False
            assert len(body0["playbooks"]) >= 5

            # 2. 保存密钥后脱敏返回，绝不回传明文
            r1 = client.put(
                "/api/ai/config",
                json={"api_key": "sk-test-secret-1234567890", "model": "deepseek-reasoner", "max_steps": 6},
            )
            assert r1.status_code == 200
            body1 = r1.json()
            assert body1["configured"] is True
            assert body1["model"] == "deepseek-reasoner"
            assert body1["max_steps"] == 6
            assert "sk-test-secret-1234567890" not in json.dumps(body1)
            assert body1["api_key_masked"].startswith("sk-t")

            # 3. 清除密钥
            r2 = client.put("/api/ai/config", json={"clear_api_key": True})
            assert r2.status_code == 200
            assert r2.json()["configured"] is False

            # 4. 工具清单：23 个 MCP 工具 + 1 个前端导航工具 = 24
            rt = client.get("/api/ai/tools")
            assert rt.status_code == 200
            td = rt.json()
            assert td["count"] == 24
            assert td["high_risk_count"] == 5
            names = {t["name"] for t in td["tools"]}
            assert "schedule_system_overview" in names
            assert "schedule_control_module" in names
            assert "schedule_ui_navigate" in names
    finally:
        api_routes.store = orig_store
        ai_router_mod.harness = orig_harness


def test_ai_local_harness_fallback_without_api_key(tmp_path, monkeypatch):
    """未配置 DeepSeek Key 时，本地实用 Harness 模式仍可调用真实 MCP 工具生成简报与直达按钮。"""
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    orig_store, orig_harness, _ = _setup_isolated_env(tmp_path)
    try:
        with TestClient(app) as client:
            resp = client.post(
                "/api/ai/chat/stream",
                json={
                    "message": "生成值班简报",
                    "playbook_id": "daily_briefing",
                    "page_context": {"view": "home", "solver": "highs", "lang": "zh-CN"},
                },
            )
            assert resp.status_code == 200
            assert "text/event-stream" in resp.headers.get("content-type", "")
            evs = _parse_sse(resp.text)
            ev_names = [e[0] for e in evs]
            assert "session" in ev_names
            assert "tool_start" in ev_names
            assert "tool_result" in ev_names
            assert "delta" in ev_names
            assert "ui_action" in ev_names
            assert "done" in ev_names

            full_text = "".join(d.get("content", "") for n, d in evs if n == "delta")
            assert "南极秦岭站当前运行值班简报" in full_text
            assert "| 层级 |" in full_text

            sid = next(d["session_id"] for n, d in evs if n == "session")
            s_detail = client.get(f"/api/ai/sessions/{sid}")
            assert s_detail.status_code == 200
            assert len(s_detail.json()["messages"]) >= 2

            # 删除会话
            d_resp = client.delete(f"/api/ai/sessions/{sid}")
            assert d_resp.status_code == 200 and d_resp.json()["deleted"] is True
    finally:
        api_routes.store = orig_store
        ai_router_mod.harness = orig_harness


def test_ai_deepseek_multi_step_and_high_risk_approval_loop(tmp_path, monkeypatch):
    """Mock DeepSeek 流式调用，端到端验证多轮工具编排、R1 推理流及高危控机强制审批拦截与续跑。"""
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    call_counter = {"n": 0}

    async def fake_deepseek_streamer(
        cfg: AIConfig,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> AsyncIterator[dict[str, Any]]:
        call_counter["n"] += 1
        step = call_counter["n"]
        # 第 1 次：先流式输出一段思考，然后调用只读工具 schedule_system_overview 与前端跳转按钮
        if step == 1:
            yield {"choices": [{"delta": {"reasoning_content": "先检查站区运行总览。"}}]}
            yield {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "id": "call_ov_1",
                                    "type": "function",
                                    "function": {"name": "schedule_system_overview", "arguments": "{}"},
                                },
                                {
                                    "index": 1,
                                    "id": "call_nav_2",
                                    "type": "function",
                                    "function": {
                                        "name": "schedule_ui_navigate",
                                        "arguments": json.dumps(
                                            {"target": "weekly/output?view=compare", "label": "打开周前对比", "auto_open": False},
                                            ensure_ascii=False,
                                        ),
                                    },
                                },
                            ]
                        }
                    }
                ],
                "usage": {"prompt_tokens": 100, "completion_tokens": 25, "total_tokens": 125},
            }
            return

        # 第 2 次：故意尝试带 confirm=True 直接调用高危控机工具，验证 Harness 强制剥离并弹出审批卡
        if step == 2:
            yield {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "id": "call_ctrl_3",
                                    "type": "function",
                                    "function": {
                                        "name": "schedule_control_module",
                                        "arguments": json.dumps(
                                            {
                                                "module": "weekly",
                                                "action": "pause",
                                                "note": "AI 巡检测试暂停",
                                                "confirm": True,  # 故意试图绕过，应被 Harness 拦截！
                                            },
                                            ensure_ascii=False,
                                        ),
                                    },
                                }
                            ]
                        }
                    }
                ],
                "usage": {"prompt_tokens": 160, "completion_tokens": 30, "total_tokens": 190},
            }
            return

        # 第 3 次（人工点击确认执行后自动续跑）：根据高危工具真实执行结果输出总结
        last_tool_msg = next((m for m in reversed(messages) if m.get("role") == "tool"), None)
        assert last_tool_msg is not None
        assert "paused" in last_tool_msg["content"] or "weekly" in last_tool_msg["content"]
        yield {"choices": [{"delta": {"content": "已完成人工审批：周前计划模块已进入 **暂停** 状态。"}}]}
        yield {"choices": [], "usage": {"prompt_tokens": 200, "completion_tokens": 20, "total_tokens": 220}}

    orig_store, orig_harness, _ = _setup_isolated_env(tmp_path, llm_streamer=fake_deepseek_streamer)
    try:
        with TestClient(app) as client:
            client.put("/api/ai/config", json={"api_key": "sk-mock-deepseek-key", "model": "deepseek-reasoner"})

            # 发起多轮对话 → 应自动跑完只读工具，并在高危控机工具处暂停等待人工审批
            r1 = client.post(
                "/api/ai/chat/stream",
                json={"message": "检查总览并暂停周前模块", "page_context": {"view": "weekly"}},
            )
            assert r1.status_code == 200
            evs1 = _parse_sse(r1.text)
            ev1_names = [e[0] for e in evs1]
            assert "reasoning_delta" in ev1_names
            assert "ui_action" in ev1_names
            assert "approval_required" in ev1_names

            done1 = next(d for n, d in evs1 if n == "done")
            assert done1["status"] == "awaiting_approval"
            sid = done1["session_id"]
            apr_ev = next(d for n, d in evs1 if n == "approval_required")
            assert apr_ev["tool"] == "schedule_control_module"
            approval_id = apr_ev["approval_id"]

            # 此时模块尚未被暂停（验证高危门禁真实生效：auto_enabled 仍为 True）
            assert client.get("/api/modules/weekly/control").json()["auto_enabled"] is True

            # 人工点击「确认执行」→ 解锁执行并续跑 DeepSeek 输出最终总结
            r2 = client.post(
                f"/api/ai/sessions/{sid}/approve",
                json={"approval_id": approval_id, "approved": True},
            )
            assert r2.status_code == 200
            evs2 = _parse_sse(r2.text)
            ev2_names = [e[0] for e in evs2]
            assert "approval_resolved" in ev2_names
            assert "delta" in ev2_names
            done2 = next(d for n, d in evs2 if n == "done")
            assert done2["status"] == "completed"

            final_text = "".join(d.get("content", "") for n, d in evs2 if n == "delta")
            assert "暂停" in final_text
            # 验证高危控机确实已落盘生效（auto_enabled 变为 False）
            assert client.get("/api/modules/weekly/control").json()["auto_enabled"] is False

            # 验证「取消高危审批（approved=False）」分支
            call_counter["n"] = 1  # 让下一次调用直接进入高危控机拦截分支
            r3 = client.post(
                "/api/ai/chat/stream",
                json={"session_id": sid, "message": "再暂停一次"},
            )
            evs3 = _parse_sse(r3.text)
            apr_id2 = next(d["approval_id"] for n, d in evs3 if n == "approval_required")
            r4 = client.post(
                f"/api/ai/sessions/{sid}/approve",
                json={"approval_id": apr_id2, "approved": False},
            )
            assert r4.status_code == 200
            evs4 = _parse_sse(r4.text)
            res4 = next(d for n, d in evs4 if n == "approval_resolved")
            assert res4["approved"] is False
            done4 = next(d for n, d in evs4 if n == "done")
            assert done4["status"] == "cancelled"
    finally:
        api_routes.store = orig_store
        ai_router_mod.harness = orig_harness
