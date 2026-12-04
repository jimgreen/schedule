"""DeepSeek + Agent Harness AI 助手端到端单元测试（Python 3.11 兼容）。"""

from __future__ import annotations

import asyncio
import importlib
import json
from collections.abc import AsyncIterator
from typing import Any

import httpx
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


def test_ai_runs_steer_cancel_and_cross_user_isolation(tmp_path, monkeypatch):
    """验证运行中实时插入指令（Steer）、跨用户越权防护与历史指令定点删除/清空隔离。"""
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    gates: dict[str, asyncio.Event] = {}

    async def slow_steer_streamer(
        cfg: AIConfig,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> AsyncIterator[dict[str, Any]]:
        has_steer = any(
            m.get("role") == "user" and "【运行中插入补充/修正】" in (m.get("content") or "")
            for m in messages
        )
        if not has_steer:
            gates["started"].set()
            await asyncio.wait_for(gates["continue"].wait(), timeout=5.0)
            yield {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "id": "call_s1",
                                    "type": "function",
                                    "function": {"name": "schedule_runtime_state_get", "arguments": "{}"},
                                }
                            ]
                        }
                    }
                ]
            }
            return

        steer_msg = next(
            m["content"]
            for m in reversed(messages)
            if m.get("role") == "user" and "【运行中插入补充/修正】" in (m.get("content") or "")
        )
        yield {"choices": [{"delta": {"content": f"已采纳插队要求：{steer_msg}"}}]}

    orig_store, orig_harness, _ = _setup_isolated_env(tmp_path, llm_streamer=slow_steer_streamer)
    try:
        async def _run_scenario():
            gates["started"] = asyncio.Event()
            gates["continue"] = asyncio.Event()
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                await client.put("/api/ai/config", json={"api_key": "sk-mock-steer", "model": "deepseek-chat"})

                # 用户 B 先留下一条历史记录（测试隔离性）
                ai_router_mod.harness.sessions.create_run(
                    session_id=ai_router_mod.harness.sessions.ensure_session(None, "deepseek-chat", "B任务", client_id="user-b")["session_id"],
                    client_id="user-b",
                    prompt="用户B的独立任务",
                    model="deepseek-chat",
                )
                b_runs_init = (await client.get("/api/ai/runs", headers={"X-AI-Client-Id": "user-b"})).json()["runs"]
                assert len(b_runs_init) == 1
                ai_router_mod.harness.sessions.update_run(b_runs_init[0]["run_id"], status="done", reply="B完成")

                # 用户 A 启动流式任务并在运行中插入补充指令
                stream_task = asyncio.create_task(
                    client.post(
                        "/api/ai/chat/stream",
                        headers={"X-AI-Client-Id": "user-a"},
                        json={"message": "检查当前能量初态"},
                    )
                )
                await asyncio.wait_for(gates["started"].wait(), timeout=5.0)
                st_a = (await client.get("/api/ai/status", headers={"X-AI-Client-Id": "user-a"})).json()
                assert len(st_a["client_active_runs"]) == 1
                run_id_a = st_a["client_active_runs"][0]

                # 跨用户越权防护：用户 B 试图对用户 A 的运行任务 steer / cancel / delete 必须被拒绝
                b_steer = (
                    await client.post(
                        f"/api/ai/runs/{run_id_a}/steer",
                        headers={"X-AI-Client-Id": "user-b"},
                        json={"text": "越权插入"},
                    )
                ).json()
                assert b_steer["injected"] is False

                b_del = await client.delete(f"/api/ai/runs/{run_id_a}", headers={"X-AI-Client-Id": "user-b"})
                assert b_del.status_code == 404

                # 用户 A 本人实时插入补充指令成功
                a_steer = (
                    await client.post(
                        f"/api/ai/runs/{run_id_a}/steer",
                        headers={"X-AI-Client-Id": "user-a"},
                        json={"text": "顺便重点标出储氢余量"},
                    )
                ).json()
                assert a_steer["injected"] is True

                gates["continue"].set()
                resp_a = await stream_task
                assert resp_a.status_code == 200
                evs = _parse_sse(resp_a.text)
                assert any(n == "steer_applied" for n, _ in evs)
                full_reply = "".join(d.get("content", "") for n, d in evs if n == "delta")
                assert "顺便重点标出储氢余量" in full_reply

                # 用户 A 清空全部历史，不得影响用户 B
                clr = (await client.delete("/api/ai/runs", headers={"X-AI-Client-Id": "user-a"})).json()
                assert clr["deleted_count"] == 1
                assert len((await client.get("/api/ai/runs", headers={"X-AI-Client-Id": "user-a"})).json()["runs"]) == 0
                assert len((await client.get("/api/ai/runs", headers={"X-AI-Client-Id": "user-b"})).json()["runs"]) == 1

        asyncio.run(_run_scenario())
    finally:
        api_routes.store = orig_store
        ai_router_mod.harness = orig_harness


def test_ai_concurrent_60_independent_users_zero_conflict(tmp_path, monkeypatch):
    """60 位独立用户（>50 人目标）同时并发发起流式 AI 交互、查历史与清空隔离压力测试。"""
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    user_count = 60

    async def multi_user_streamer(
        cfg: AIConfig,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> AsyncIterator[dict[str, Any]]:
        user_msg = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        has_tool = any(m.get("role") == "tool" for m in messages)
        if not has_tool:
            await asyncio.sleep(0.01)
            yield {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "id": f"tc_{abs(hash(user_msg)) % 100000}",
                                    "type": "function",
                                    "function": {"name": "schedule_runtime_state_get", "arguments": "{}"},
                                }
                            ]
                        }
                    }
                ]
            }
            return
        yield {"choices": [{"delta": {"content": f"独立完成响应::{user_msg}"}}]}

    orig_store, orig_harness, _ = _setup_isolated_env(tmp_path, llm_streamer=multi_user_streamer)
    try:
        async def _run_60_users():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                await client.put("/api/ai/config", json={"api_key": "sk-mock-60-users", "model": "deepseek-chat"})

                async def one_user(idx: int):
                    cid = f"eng-{idx:02d}"
                    tag = f"UID={cid}"
                    resp = await client.post(
                        "/api/ai/chat/stream",
                        headers={"X-AI-Client-Id": cid},
                        json={"message": f"请巡检站区状态 [{tag}]"},
                    )
                    assert resp.status_code == 200
                    evs = _parse_sse(resp.text)
                    done = next((d for n, d in evs if n == "done"), None)
                    assert done is not None and done["status"] == "completed"
                    reply = "".join(d.get("content", "") for n, d in evs if n == "delta")
                    assert tag in reply

                    # 每位用户拉取历史，确认 100% 仅看到自己的 1 条指令且无串台
                    runs = (await client.get("/api/ai/runs", headers={"X-AI-Client-Id": cid})).json()["runs"]
                    assert len(runs) == 1
                    assert tag in runs[0]["prompt"]
                    assert tag in runs[0]["reply"]
                    return cid, runs[0]["run_id"]

                results = await asyncio.gather(*(one_user(i) for i in range(user_count)))
                assert len(results) == user_count

                # 前 5 位用户清空/删除自己的历史，其余 55 位用户历史记录必须 100% 完好
                for i in range(5):
                    cid = f"eng-{i:02d}"
                    d = (await client.delete("/api/ai/runs", headers={"X-AI-Client-Id": cid})).json()
                    assert d["deleted_count"] == 1
                    assert len((await client.get("/api/ai/runs", headers={"X-AI-Client-Id": cid})).json()["runs"]) == 0

                for i in range(5, user_count):
                    cid = f"eng-{i:02d}"
                    runs = (await client.get("/api/ai/runs", headers={"X-AI-Client-Id": cid})).json()["runs"]
                    assert len(runs) == 1 and f"UID={cid}" in runs[0]["prompt"]

        asyncio.run(_run_60_users())
    finally:
        api_routes.store = orig_store
        ai_router_mod.harness = orig_harness
