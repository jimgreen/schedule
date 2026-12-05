"""DeepSeek + Agent Harness 核心执行引擎（指令账本、多轮编排、实时插队 Steer、优雅中止与高危审批闭环）。"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from .config import AIConfig, CONFIG_PATH, load_ai_config, resolve_chat_endpoint
from .session_store import AISessionStore, DEFAULT_SESSIONS_DB, normalize_client_id
from .tools_bridge import (
    build_openai_tools,
    compact_json_for_llm,
    invoke_harness_tool,
)

# 共享高并发异步 HTTP 连接池（支持 ≥50 人同时流式调用 DeepSeek API 零排队阻塞）
_SHARED_HTTP_LIMITS = httpx.Limits(max_connections=200, max_keepalive_connections=100, keepalive_expiry=30.0)
_shared_http_client: httpx.AsyncClient | None = None


def _get_shared_http_client() -> httpx.AsyncClient:
    global _shared_http_client
    if _shared_http_client is None or _shared_http_client.is_closed:
        _shared_http_client = httpx.AsyncClient(limits=_SHARED_HTTP_LIMITS)
    return _shared_http_client

# 内置实用场景 Playbook 定义（前端快捷胶囊与本地直连模式共用）
QUICK_PLAYBOOKS: list[dict[str, str]] = [
    {
        "id": "daily_briefing",
        "label_zh": "值班简报",
        "label_en": "Shift Briefing",
        "label_ru": "Сводка смены",
        "prompt": (
            "请为值班工程师生成南极秦岭站当前调度运行简报：调用全站总览、实时设备初态与周前/日前多模式对比，"
            "用紧凑 Markdown 表格汇总绿电渗透率、消纳率、柴油消耗(L)、零柴时段、储氢/SOC 裕度与最优节油方案，"
            "并附带直达相关页面的按钮。"
        ),
    },
    {
        "id": "security_diagnosis",
        "label_zh": "安全诊断",
        "label_en": "Security Audit",
        "label_ru": "Аудит безопасности",
        "prompt": (
            "请诊断南极秦岭站三层计划的孤岛运行安全边界（旋转备用余量、构网占比、违规项及实时储氢/SOC 裕度），"
            "如发现告警或柴油偏高，给出具体可执行的隔离模式调参建议。"
        ),
    },
    {
        "id": "diesel_compare",
        "label_zh": "三层减柴对比",
        "label_en": "Diesel Compare",
        "label_ru": "Сравнение дизеля",
        "prompt": (
            "请分别调用周前（weekly）、日前（daily）、日内（intraday）的多模式对比工具，"
            "汇总各层级最优节油方案、相对基准节油率与弃电情况，并给出打开周前/日前评价对比页的快捷按钮。"
        ),
    },
    {
        "id": "blizzard_stress",
        "label_zh": "风电骤降压测",
        "label_en": "Wind Drop Stress",
        "label_ru": "Стресс-тест ветра",
        "prompt": (
            "请在日内滚动（intraday）层级执行一次隔离的极地风电骤降压测：先查看现有模式，克隆一个隔离测试模式"
            "（如 wind_drop_20，绝不修改原生产模式），将 wind_scale 设为 0.80 后运行严格 MILP 求解，"
            "并与原基准方案对比柴油增量、弃电量与安全校核结果。"
        ),
    },
    {
        "id": "datasource_check",
        "label_zh": "库源巡检",
        "label_en": "DB Inspection",
        "label_ru": "Проверка БД",
        "prompt": (
            "请巡检站区五大 RTDB/SQLite 数据库（devices/renewgen/load/weather/schedule）的在线状态、"
            "最新预测数据窗口与严密 MILP 求解器可用性，输出简明巡检表。"
        ),
    },
]

SYSTEM_PROMPT_BASE = """你是「南极秦岭站高比例新能源微电网三层协同 MILP 调度平台」的工程 AI 调度助手，运行在受控的 Agent Harness 框架内。

【铁律与风格】
1. 100% 真源零造数：所有功率、油耗(L)、绿电渗透率(%)、储氢(kg)、SOC(%)、计划编号和安全状态必须来自工具真实返回，严禁凭空编造或猜测数字。
2. 严守工程表达：回复简洁、专业、高密度，优先使用紧凑 Markdown 表格和短要点，不写客套话或冗长说教；数值带明确单位（kW / kWh / L / kg / %）。
3. 隔离压测优先：当用户要求调参试算、风电骤降/暴雪压测或对比实验时，必须先用 `schedule_mode_clone` 克隆隔离计算模式再修改和求解，绝不擅自覆盖生产默认模式。
4. 高危控机安全边界：涉及模块控制（发布/暂停/回退）、重置默认、删除模式、覆写模型或全层级同步等 5 类高危工具时，Harness 会自动拦截并弹出人工审批卡片，你只需客观说明影响范围，绝不可催促或绕过确认。
5. 实时响应补充/修正指令：若执行过程中收到标注【运行中插入补充/修正】的用户消息，必须立即采纳并在当前结论中落实。
6. 界面协同联动：在给出核心分析或求解结果后，适时调用 `schedule_ui_navigate`（通常 `auto_open=false`）附上 1–2 个直达按钮（如打开周前评价对比页 `weekly/output?view=compare` 或对应大屏），仅在用户明确说“帮我打开/切到某页”时将 `auto_open=true`。
"""


@dataclass
class ActiveRunControl:
    """运行中指令的实时控制句柄（按 client_id + run_id 双键隔离，支持 Steer 与 Cancel）。"""

    run_id: str
    session_id: str
    client_id: str = "default"
    started_at: float = field(default_factory=time.perf_counter)
    cancel_event: asyncio.Event = field(default_factory=asyncio.Event)
    steer_queue: list[dict[str, Any]] = field(default_factory=list)
    applied_steers: list[dict[str, Any]] = field(default_factory=list)
    steps: list[dict[str, Any]] = field(default_factory=list)
    ui_actions: list[dict[str, Any]] = field(default_factory=list)
    reasoning_parts: list[str] = field(default_factory=list)
    content_parts: list[str] = field(default_factory=list)


def _now_hhmmss() -> str:
    return datetime.now().strftime("%H:%M:%S")


def _build_system_prompt(page_context: dict[str, Any] | None) -> str:
    ctx = page_context or {}
    lines = [SYSTEM_PROMPT_BASE.strip(), "", "【当前值班界面上下文】"]
    view = ctx.get("view") or "home"
    lines.append(f"- 当前门户视图：{view}")
    if ctx.get("module"):
        lines.append(f"- 当前调度层级模块：{ctx.get('module')}（子页：{ctx.get('subpage') or 'screen'}）")
    if ctx.get("solver"):
        lines.append(f"- 当前界面选定 MILP 求解器：{ctx.get('solver')}")
    lang = ctx.get("lang") or "zh-CN"
    if lang == "en-US":
        lines.append("- 用户界面语言为 English (en-US)，请优先使用简洁专业的英文回复（保留必要设备代号）。")
    elif lang == "ru-RU":
        lines.append("- 用户界面语言为 Русский (ru-RU)，请优先使用简洁专业的俄文回复。")
    else:
        lines.append("- 用户界面语言为简体中文（zh-CN），请始终使用规范简体中文回复。")
    return "\n".join(lines)


def _history_to_openai_messages(
    history: list[dict[str, Any]],
    system_prompt: str,
    max_messages: int = 36,
) -> list[dict[str, Any]]:
    """将数据库历史消息清洗为合法的 OpenAI messages 序列（确保 tool_calls 与 tool 严格成对）。"""
    recent = history[-max_messages:] if len(history) > max_messages else list(history)
    while recent and recent[0].get("role") == "tool":
        recent.pop(0)

    messages: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    pending_tool_ids: set[str] = set()

    for row in recent:
        role = row.get("role")
        if role == "user":
            if pending_tool_ids:
                for tid in sorted(pending_tool_ids):
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tid,
                            "content": json.dumps({"status": "interrupted"}, ensure_ascii=False),
                        }
                    )
                pending_tool_ids.clear()
            messages.append({"role": "user", "content": row.get("content") or ""})
        elif role == "assistant":
            if pending_tool_ids:
                for tid in sorted(pending_tool_ids):
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tid,
                            "content": json.dumps({"status": "interrupted"}, ensure_ascii=False),
                        }
                    )
                pending_tool_ids.clear()
            msg: dict[str, Any] = {"role": "assistant", "content": row.get("content") or ""}
            tcs = row.get("tool_calls")
            if isinstance(tcs, list) and tcs:
                msg["tool_calls"] = tcs
                for tc in tcs:
                    if isinstance(tc, dict) and tc.get("id"):
                        pending_tool_ids.add(str(tc["id"]))
            messages.append(msg)
        elif role == "tool":
            tid = str(row.get("tool_call_id") or "")
            if tid and tid in pending_tool_ids:
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tid,
                        "content": row.get("content") or "{}",
                    }
                )
                pending_tool_ids.discard(tid)

    return messages


def _safe_parse_json_args(raw_args: str) -> dict[str, Any]:
    text = (raw_args or "").strip()
    if not text:
        return {}
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except Exception:
        return {}


async def default_deepseek_streamer(
    cfg: AIConfig,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
) -> AsyncIterator[dict[str, Any]]:
    """通过 httpx 异步流式调用 DeepSeek OpenAI 兼容 /chat/completions 接口。"""
    endpoint = resolve_chat_endpoint(cfg.base_url)
    payload: dict[str, Any] = {
        "model": cfg.model,
        "messages": messages,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    if cfg.model != "deepseek-reasoner":
        payload["temperature"] = cfg.temperature

    headers = {
        "Authorization": f"Bearer {cfg.api_key}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    }

    client = _get_shared_http_client()
    req_timeout = httpx.Timeout(cfg.timeout_seconds, connect=15.0)
    async with client.stream("POST", endpoint, headers=headers, json=payload, timeout=req_timeout) as resp:
        if resp.status_code != 200:
            raw_err = (await resp.aread()).decode("utf-8", errors="replace")
            err_msg = raw_err[:320]
            try:
                err_obj = json.loads(raw_err)
                err_msg = (err_obj.get("error") or {}).get("message") or err_msg
            except Exception:
                pass
            raise RuntimeError(f"DeepSeek API HTTP {resp.status_code}: {err_msg}")

        async for line in resp.aiter_lines():
            if not line or not line.startswith("data:"):
                continue
            chunk_str = line[5:].strip()
            if not chunk_str:
                continue
            if chunk_str == "[DONE]":
                break
            try:
                chunk = json.loads(chunk_str)
            except Exception:
                continue
            yield chunk


LLMStreamer = Callable[
    [AIConfig, list[dict[str, Any]], list[dict[str, Any]]],
    AsyncIterator[dict[str, Any]],
]


class AgentHarness:
    """秦岭站调度智能体 Harness：统筹 DeepSeek 流式推理、23+1 工具编排、实时插队、优雅中止与高危审批。"""

    def __init__(
        self,
        *,
        session_store: AISessionStore | None = None,
        config_path: Path = CONFIG_PATH,
        llm_streamer: LLMStreamer | None = None,
    ) -> None:
        self.sessions = session_store or AISessionStore(DEFAULT_SESSIONS_DB)
        self.config_path = config_path
        self._llm_streamer = llm_streamer or default_deepseek_streamer
        self._active_runs: dict[str, ActiveRunControl] = {}

    def _effective_config(self, model_override: str | None = None) -> AIConfig:
        cfg = load_ai_config(self.config_path)
        if model_override and model_override.strip():
            cfg = cfg.model_copy(update={"model": model_override.strip()})
        return cfg

    # =========================================================================
    # 运行中实时控制：插队注入（Steer）与优雅中止（Cancel）
    # =========================================================================

    def steer_run(self, run_id: str, text: str, *, client_id: str = "default") -> dict[str, Any]:
        """向本人的运行中指令实时注入补充/修正指令（严格校验 client_id 防越权串台）。"""
        cid = normalize_client_id(client_id)
        clean = (text or "").strip()
        if not clean:
            return {"injected": False, "detail": "插入内容不能为空"}
        ctrl = self._active_runs.get(run_id)
        if ctrl is None or ctrl.client_id != cid:
            return {"injected": False, "run_id": run_id, "detail": "目标指令未在运行中或无权操作"}
        entry = {
            "text": clean,
            "status": "injected",
            "ts": datetime.now(timezone.utc).isoformat(),
            "time": _now_hhmmss(),
        }
        ctrl.steer_queue.append(entry)
        ctrl.applied_steers.append(entry)
        self.sessions.update_run(run_id, steers=ctrl.applied_steers)
        return {"injected": True, "run_id": run_id, "steer": entry, "steer_count": len(ctrl.applied_steers)}

    def cancel_run(self, run_id: str | None = None, *, client_id: str = "default") -> dict[str, Any]:
        """优雅中止当前 client_id 名下指定（或全部）运行中指令，绝不干扰其他在线用户。"""
        cid = normalize_client_id(client_id)
        cancelled: list[str] = []
        if run_id:
            ctrl = self._active_runs.get(run_id)
            if ctrl and ctrl.client_id == cid:
                ctrl.cancel_event.set()
                cancelled.append(run_id)
            else:
                row = self.sessions.get_run(run_id, client_id=cid)
                if row and row.get("status") == "working":
                    self.sessions.update_run(run_id, status="cancelled")
                    cancelled.append(run_id)
        else:
            for rid, ctrl in list(self._active_runs.items()):
                if ctrl.client_id == cid:
                    ctrl.cancel_event.set()
                    cancelled.append(rid)
        return {"cancelled": bool(cancelled), "cancelled_run_ids": cancelled}

    def active_status(self, client_id: str = "default") -> dict[str, Any]:
        """返回全站并发活跃任务数与当前客户端活跃任务数。"""
        cid = normalize_client_id(client_id)
        all_active = list(self._active_runs.values())
        own_active = [c.run_id for c in all_active if c.client_id == cid]
        active_clients = {c.client_id for c in all_active}
        return {
            "client_id": cid,
            "client_active_runs": own_active,
            "total_active_runs": len(all_active),
            "active_client_count": len(active_clients),
            "max_supported_concurrency": 64,
        }

    def _drain_pending_steers(self, ctrl: ActiveRunControl) -> list[dict[str, Any]]:
        """把等待注入的补充指令正式落入会话消息流，并返回需要推送给前端的事件。"""
        if not ctrl.steer_queue:
            return []
        drained = list(ctrl.steer_queue)
        ctrl.steer_queue.clear()
        events: list[dict[str, Any]] = []
        for entry in drained:
            self.sessions.append_message(
                ctrl.session_id,
                "user",
                f"【运行中插入补充/修正】{entry['text']}",
                run_id=ctrl.run_id,
                meta={"steer": True},
            )
            step_item = {
                "time": entry.get("time") or _now_hhmmss(),
                "kind": "steer",
                "text": f"↳ 已注入补充指令：{entry['text']}",
                "ok": True,
            }
            ctrl.steps.append(step_item)
            events.append({"event": "steer_applied", "run_id": ctrl.run_id, "steer": entry})
        self.sessions.update_run(ctrl.run_id, steers=ctrl.applied_steers, steps=ctrl.steps)
        return events

    def _finalize_run(
        self,
        ctrl: ActiveRunControl,
        *,
        status: str,
        reply: str = "",
        usage: dict[str, Any] | None = None,
        error: str = "",
    ) -> None:
        elapsed_ms = round((time.perf_counter() - ctrl.started_at) * 1000.0, 1)
        if status == "done" and ctrl.applied_steers:
            for st in ctrl.applied_steers:
                st["status"] = "done"
        self.sessions.update_run(
            ctrl.run_id,
            status=status,
            steers=ctrl.applied_steers,
            steps=ctrl.steps,
            reasoning="".join(ctrl.reasoning_parts),
            reply=reply or "".join(ctrl.content_parts),
            ui_actions=ctrl.ui_actions,
            usage=usage or {},
            error=error,
            elapsed_ms=elapsed_ms,
        )

    # =========================================================================
    # 主流式执行入口
    # =========================================================================

    async def run_chat_stream(
        self,
        *,
        session_id: str | None,
        message: str,
        client_id: str = "default",
        model: str | None = None,
        page_context: dict[str, Any] | None = None,
        playbook_id: str | None = None,
        display_title: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """执行一轮完整的指令流式推理与多步工具编排（严格按 client_id 隔离）。"""
        cid = normalize_client_id(client_id)
        cfg = self._effective_config(model)
        clean_msg = (message or "").strip()
        if not clean_msg:
            yield {"event": "error", "detail": "消息内容不能为空"}
            return

        pb_title = next(
            (pb["label_zh"] for pb in QUICK_PLAYBOOKS if playbook_id and pb["id"] == playbook_id),
            None,
        )
        first_title = (display_title or pb_title or clean_msg.replace("\n", " "))[:48]
        sess = self.sessions.ensure_session(session_id, model=cfg.model, title=first_title, client_id=cid)
        sid = sess["session_id"]
        if sess.get("title") in ("新对话", "") and first_title:
            self.sessions.touch_session(sid, title=first_title, model=cfg.model)
        else:
            self.sessions.touch_session(sid, model=cfg.model)

        mode = "deepseek" if cfg.api_key else "local_harness"
        run_rec = self.sessions.create_run(
            session_id=sid,
            client_id=cid,
            prompt=clean_msg,
            display_title=first_title,
            model=cfg.model,
            mode=mode,
        )
        rid = run_rec["run_id"]
        ctrl = ActiveRunControl(run_id=rid, session_id=sid, client_id=cid)
        self._active_runs[rid] = ctrl

        self.sessions.append_message(
            sid,
            "user",
            clean_msg,
            run_id=rid,
            meta={"page_context": page_context or {}, "display_title": first_title, "client_id": cid},
        )
        yield {
            "event": "session",
            "session_id": sid,
            "client_id": cid,
            "run_id": rid,
            "title": first_title,
            "model": cfg.model,
            "mode": mode,
        }

        try:
            if not cfg.api_key:
                async for ev in self._run_local_harness_stream(
                    ctrl=ctrl,
                    message=clean_msg,
                    playbook_id=playbook_id,
                    page_context=page_context,
                ):
                    yield ev
                return

            async for ev in self._run_deepseek_loop(
                ctrl=ctrl,
                cfg=cfg,
                page_context=page_context,
            ):
                yield ev
        finally:
            self._active_runs.pop(rid, None)

    async def resume_approval_stream(
        self,
        *,
        session_id: str,
        approval_id: str,
        approved: bool,
        client_id: str = "default",
        model: str | None = None,
        page_context: dict[str, Any] | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """人工点击高危操作审批卡片后，执行或取消该高危工具并续跑 Agent Harness（强校验 client_id 归属）。"""
        cid = normalize_client_id(client_id)
        pending = self.sessions.get_pending_approval(approval_id, client_id=cid)
        if not pending or pending.get("session_id") != session_id:
            yield {"event": "error", "detail": f"未找到对应的审批记录或无权操作: {approval_id}"}
            return
        if pending.get("status") != "pending":
            yield {"event": "error", "detail": f"审批记录 {approval_id} 已处理（{pending.get('status')}）"}
            return

        tool_name = pending["tool_name"]
        tool_call_id = pending["tool_call_id"]
        arguments = dict(pending.get("arguments") or {})
        saved_ctx = dict(pending.get("context") or {})
        effective_ctx = page_context or saved_ctx
        cfg = self._effective_config(model)
        rid = pending.get("run_id") or f"run-{approval_id[-8:]}"

        existing_run = self.sessions.get_run(rid, client_id=cid)
        ctrl = ActiveRunControl(
            run_id=rid,
            session_id=session_id,
            client_id=cid,
            applied_steers=list((existing_run or {}).get("steers") or []),
            steps=list((existing_run or {}).get("steps") or []),
            ui_actions=list((existing_run or {}).get("ui_actions") or []),
            reasoning_parts=[(existing_run or {}).get("reasoning") or ""],
            content_parts=[(existing_run or {}).get("reply") or ""],
        )
        self._active_runs[rid] = ctrl
        if existing_run:
            self.sessions.update_run(rid, status="working")

        try:
            if not approved:
                self.sessions.resolve_approval(approval_id, "rejected")
                cancel_payload = {
                    "status": "cancelled_by_user",
                    "tool": tool_name,
                    "target": pending.get("target") or tool_name,
                    "message": "值班工程师已取消本次高危操作，系统状态保持不变。",
                }
                self.sessions.append_message(
                    session_id,
                    "tool",
                    json.dumps(cancel_payload, ensure_ascii=False),
                    run_id=rid,
                    tool_call_id=tool_call_id,
                    tool_name=tool_name,
                    meta={"approved": False, "approval_id": approval_id},
                )
                yield {
                    "event": "approval_resolved",
                    "approval_id": approval_id,
                    "run_id": rid,
                    "approved": False,
                    "tool": tool_name,
                    "summary": "已取消高危操作",
                }
                cancel_text = f"已取消高危操作 `{tool_name}`（目标：`{pending.get('target') or '—'}`），当前运行状态未作任何变更。"
                ctrl.content_parts.append(cancel_text)
                self.sessions.append_message(session_id, "assistant", cancel_text, run_id=rid)
                self._finalize_run(ctrl, status="cancelled", reply=cancel_text)
                yield {"event": "delta", "content": cancel_text}
                yield {"event": "done", "session_id": session_id, "run_id": rid, "status": "cancelled"}
                return

            # 用户已显式确认：解锁 confirm=True 执行高危工具
            self.sessions.resolve_approval(approval_id, "approved")
            yield {
                "event": "tool_start",
                "step": 1,
                "run_id": rid,
                "tool": tool_name,
                "arguments": {**arguments, "confirm": True},
                "risk_level": "high_risk_control",
                "approved": True,
            }
            result = await invoke_harness_tool(tool_name, arguments, allow_high_risk=True)
            serialized = compact_json_for_llm(result["data"])
            self.sessions.append_message(
                session_id,
                "tool",
                serialized,
                run_id=rid,
                tool_call_id=tool_call_id,
                tool_name=tool_name,
                meta={
                    "approved": True,
                    "approval_id": approval_id,
                    "elapsed_ms": result["elapsed_ms"],
                    "ok": result["ok"],
                    "summary": result["summary"],
                },
            )
            ctrl.steps.append(
                {
                    "time": _now_hhmmss(),
                    "tool": tool_name,
                    "text": result["summary"],
                    "ok": result["ok"],
                    "elapsed_ms": result["elapsed_ms"],
                }
            )
            yield {
                "event": "tool_result",
                "step": 1,
                "run_id": rid,
                "tool": tool_name,
                "ok": result["ok"],
                "risk_level": "high_risk_control",
                "elapsed_ms": result["elapsed_ms"],
                "summary": result["summary"],
            }
            yield {
                "event": "approval_resolved",
                "approval_id": approval_id,
                "run_id": rid,
                "approved": True,
                "tool": tool_name,
                "ok": result["ok"],
                "summary": result["summary"],
            }
            refresh_act = {"type": "navigate", "target": "refresh", "label": "刷新当前视图", "auto_open": True}
            ctrl.ui_actions.append(refresh_act)
            yield {"event": "ui_action", "action": refresh_act}

            if not cfg.api_key:
                done_text = f"已按人工确认执行 `{tool_name}`：{result['summary']}。"
                ctrl.content_parts.append(done_text)
                self.sessions.append_message(session_id, "assistant", done_text, run_id=rid)
                self._finalize_run(ctrl, status="done", reply=done_text)
                yield {"event": "delta", "content": done_text}
                yield {"event": "done", "session_id": session_id, "run_id": rid, "status": "completed"}
                return

            async for ev in self._run_deepseek_loop(
                ctrl=ctrl,
                cfg=cfg,
                page_context=effective_ctx,
            ):
                yield ev
        finally:
            self._active_runs.pop(rid, None)

    async def _run_deepseek_loop(
        self,
        *,
        ctrl: ActiveRunControl,
        cfg: AIConfig,
        page_context: dict[str, Any] | None,
    ) -> AsyncIterator[dict[str, Any]]:
        """标准多轮 ReAct / Tool-Use Harness 循环（支持每步前实时注入 Steer 与响应 Cancel）。"""
        openai_tools, tool_meta = await build_openai_tools()
        system_prompt = _build_system_prompt(page_context)
        total_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        sid = ctrl.session_id
        rid = ctrl.run_id

        for step in range(1, cfg.max_steps + 1):
            if ctrl.cancel_event.is_set():
                self._finalize_run(ctrl, status="cancelled", usage=total_usage)
                yield {"event": "done", "session_id": sid, "run_id": rid, "status": "cancelled", "steps": step, "usage": total_usage}
                return

            # 每步开始前消费运行中插入的补充/修正指令
            for steer_ev in self._drain_pending_steers(ctrl):
                yield steer_ev

            history = self.sessions.get_messages(sid)
            messages = _history_to_openai_messages(history, system_prompt)
            yield {"event": "step_start", "run_id": rid, "step": step, "max_steps": cfg.max_steps, "model": cfg.model}

            content_parts: list[str] = []
            reasoning_parts: list[str] = []
            tool_calls_acc: dict[int, dict[str, Any]] = {}

            try:
                async for chunk in self._llm_streamer(cfg, messages, openai_tools):
                    if ctrl.cancel_event.is_set():
                        self._finalize_run(ctrl, status="cancelled", usage=total_usage)
                        yield {"event": "done", "session_id": sid, "run_id": rid, "status": "cancelled", "steps": step, "usage": total_usage}
                        return
                    usage = chunk.get("usage")
                    if isinstance(usage, dict):
                        for k in ("prompt_tokens", "completion_tokens", "total_tokens"):
                            if usage.get(k) is not None:
                                total_usage[k] += int(usage[k])
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}

                    rc = delta.get("reasoning_content")
                    if rc:
                        reasoning_parts.append(rc)
                        ctrl.reasoning_parts.append(rc)
                        yield {"event": "reasoning_delta", "content": rc, "step": step}

                    txt = delta.get("content")
                    if txt:
                        content_parts.append(txt)
                        ctrl.content_parts.append(txt)
                        yield {"event": "delta", "content": txt, "step": step}

                    tcs = delta.get("tool_calls") or []
                    for tc in tcs:
                        idx = int(tc.get("index", 0))
                        slot = tool_calls_acc.setdefault(
                            idx,
                            {
                                "id": f"call_{step}_{idx}",
                                "type": "function",
                                "function": {"name": "", "arguments": ""},
                            },
                        )
                        if tc.get("id"):
                            slot["id"] = tc["id"]
                        fn = tc.get("function") or {}
                        if fn.get("name"):
                            slot["function"]["name"] += fn["name"]
                        if fn.get("arguments"):
                            slot["function"]["arguments"] += fn["arguments"]
            except Exception as exc:
                err_text = str(exc)
                self._finalize_run(ctrl, status="error", error=err_text, usage=total_usage)
                yield {"event": "error", "run_id": rid, "detail": err_text, "step": step}
                return

            full_content = "".join(content_parts)
            full_reasoning = "".join(reasoning_parts)
            ordered_tool_calls = [tool_calls_acc[i] for i in sorted(tool_calls_acc.keys()) if tool_calls_acc[i]["function"]["name"]]

            if not ordered_tool_calls:
                self.sessions.append_message(
                    sid,
                    "assistant",
                    full_content,
                    run_id=rid,
                    reasoning=full_reasoning,
                    meta={"model": cfg.model, "steps": step, "usage": total_usage},
                )
                # 若本轮收尾期间又有新插入的补充指令，追加一轮响应以确保落实！
                if ctrl.steer_queue and step < cfg.max_steps:
                    continue
                self._finalize_run(ctrl, status="done", usage=total_usage)
                yield {
                    "event": "done",
                    "session_id": sid,
                    "run_id": rid,
                    "status": "completed",
                    "steps": step,
                    "usage": total_usage,
                }
                return

            self.sessions.append_message(
                sid,
                "assistant",
                full_content,
                run_id=rid,
                reasoning=full_reasoning,
                tool_calls=ordered_tool_calls,
                meta={"model": cfg.model, "step": step},
            )

            paused_for_approval = False
            can_parallel_read = len(ordered_tool_calls) > 1 and all(
                tool_meta.get(tc["function"]["name"], {}).get("risk_level") in ("read_only", "ui_action")
                for tc in ordered_tool_calls
            )

            if can_parallel_read:
                if ctrl.cancel_event.is_set():
                    self._finalize_run(ctrl, status="cancelled", usage=total_usage)
                    yield {"event": "done", "session_id": sid, "run_id": rid, "status": "cancelled", "steps": step, "usage": total_usage}
                    return
                prepared: list[tuple[str, str, dict[str, Any], str]] = []
                for tc in ordered_tool_calls:
                    tc_id = tc["id"]
                    t_name = tc["function"]["name"]
                    t_args = _safe_parse_json_args(tc["function"].get("arguments") or "")
                    risk_level = tool_meta.get(t_name, {}).get("risk_level", "read_only")
                    prepared.append((tc_id, t_name, t_args, risk_level))
                    yield {
                        "event": "tool_start",
                        "run_id": rid,
                        "step": step,
                        "tool": t_name,
                        "arguments": t_args,
                        "risk_level": risk_level,
                    }
                parallel_results = await asyncio.gather(
                    *(invoke_harness_tool(t_name, t_args, allow_high_risk=False) for _, t_name, t_args, _ in prepared)
                )
                for (tc_id, t_name, _t_args, risk_level), res in zip(prepared, parallel_results):
                    self.sessions.append_message(
                        sid,
                        "tool",
                        compact_json_for_llm(res["data"]),
                        run_id=rid,
                        tool_call_id=tc_id,
                        tool_name=t_name,
                        meta={
                            "elapsed_ms": res["elapsed_ms"],
                            "ok": res["ok"],
                            "risk_level": risk_level,
                            "summary": res["summary"],
                        },
                    )
                    ctrl.steps.append(
                        {
                            "time": _now_hhmmss(),
                            "tool": t_name,
                            "text": res["summary"],
                            "ok": res["ok"],
                            "elapsed_ms": res["elapsed_ms"],
                        }
                    )
                    yield {
                        "event": "tool_result",
                        "run_id": rid,
                        "step": step,
                        "tool": t_name,
                        "ok": res["ok"],
                        "risk_level": risk_level,
                        "elapsed_ms": res["elapsed_ms"],
                        "summary": res["summary"],
                    }
                    if res.get("ui_action"):
                        ctrl.ui_actions.append(res["ui_action"])
                        yield {"event": "ui_action", "action": res["ui_action"]}
                self.sessions.update_run(rid, steps=ctrl.steps)
                continue

            for tc_idx, tc in enumerate(ordered_tool_calls):
                if ctrl.cancel_event.is_set():
                    self._finalize_run(ctrl, status="cancelled", usage=total_usage)
                    yield {"event": "done", "session_id": sid, "run_id": rid, "status": "cancelled", "steps": step, "usage": total_usage}
                    return

                tc_id = tc["id"]
                t_name = tc["function"]["name"]
                t_args = _safe_parse_json_args(tc["function"].get("arguments") or "")
                meta = tool_meta.get(t_name, {})
                risk_level = meta.get("risk_level", "mcp")

                yield {
                    "event": "tool_start",
                    "run_id": rid,
                    "step": step,
                    "tool": t_name,
                    "arguments": t_args,
                    "risk_level": risk_level,
                }

                res = await invoke_harness_tool(t_name, t_args, allow_high_risk=False)

                if res.get("requires_approval"):
                    data = res["data"] if isinstance(res.get("data"), dict) else {}
                    target = str(data.get("target") or t_name)
                    impact = str(data.get("impact") or "高危写/控机操作，将修改站区配置或调度控制状态。")
                    approval = self.sessions.create_pending_approval(
                        session_id=sid,
                        client_id=ctrl.client_id,
                        run_id=rid,
                        tool_call_id=tc_id,
                        tool_name=t_name,
                        arguments=t_args,
                        target=target,
                        impact=impact,
                        context=page_context,
                    )
                    for rest_tc in ordered_tool_calls[tc_idx + 1 :]:
                        self.sessions.append_message(
                            sid,
                            "tool",
                            json.dumps(
                                {"status": "deferred_pending_approval", "message": "等待前置高危操作人工审批"},
                                ensure_ascii=False,
                            ),
                            run_id=rid,
                            tool_call_id=rest_tc["id"],
                            tool_name=rest_tc["function"]["name"],
                        )
                    ctrl.steps.append(
                        {
                            "time": _now_hhmmss(),
                            "tool": t_name,
                            "text": f"待人工确认：{target}",
                            "ok": False,
                            "elapsed_ms": res["elapsed_ms"],
                        }
                    )
                    self._finalize_run(ctrl, status="awaiting_approval", usage=total_usage)
                    yield {
                        "event": "approval_required",
                        "approval_id": approval["approval_id"],
                        "session_id": sid,
                        "run_id": rid,
                        "tool": t_name,
                        "arguments": t_args,
                        "target": target,
                        "impact": impact,
                    }
                    yield {
                        "event": "done",
                        "session_id": sid,
                        "run_id": rid,
                        "status": "awaiting_approval",
                        "approval_id": approval["approval_id"],
                        "steps": step,
                        "usage": total_usage,
                    }
                    paused_for_approval = True
                    break

                self.sessions.append_message(
                    sid,
                    "tool",
                    compact_json_for_llm(res["data"]),
                    run_id=rid,
                    tool_call_id=tc_id,
                    tool_name=t_name,
                    meta={
                        "elapsed_ms": res["elapsed_ms"],
                        "ok": res["ok"],
                        "risk_level": risk_level,
                        "summary": res["summary"],
                    },
                )
                ctrl.steps.append(
                    {
                        "time": _now_hhmmss(),
                        "tool": t_name,
                        "text": res["summary"],
                        "ok": res["ok"],
                        "elapsed_ms": res["elapsed_ms"],
                    }
                )
                self.sessions.update_run(rid, steps=ctrl.steps)
                yield {
                    "event": "tool_result",
                    "run_id": rid,
                    "step": step,
                    "tool": t_name,
                    "ok": res["ok"],
                    "risk_level": risk_level,
                    "elapsed_ms": res["elapsed_ms"],
                    "summary": res["summary"],
                }
                if res.get("ui_action"):
                    ctrl.ui_actions.append(res["ui_action"])
                    yield {"event": "ui_action", "action": res["ui_action"]}

            if paused_for_approval:
                return

        limit_msg = f"已达到 Harness 单轮最大工具步数上限（{cfg.max_steps} 步），以上为已完成步骤的数据结果；如需继续深入请补充指令。"
        ctrl.content_parts.append(limit_msg)
        self.sessions.append_message(sid, "assistant", limit_msg, run_id=rid, meta={"limit_reached": True})
        self._finalize_run(ctrl, status="done", usage=total_usage)
        yield {"event": "delta", "content": limit_msg}
        yield {"event": "done", "session_id": sid, "run_id": rid, "status": "max_steps_reached", "steps": cfg.max_steps, "usage": total_usage}

    async def _run_local_harness_stream(
        self,
        *,
        ctrl: ActiveRunControl,
        message: str,
        playbook_id: str | None,
        page_context: dict[str, Any] | None,
    ) -> AsyncIterator[dict[str, Any]]:
        """未配置 DeepSeek API Key 时的本地实用直连模式：自动调度真实 MCP 工具返回结构化真源报告。"""
        sid = ctrl.session_id
        rid = ctrl.run_id
        lower = message.lower()
        chosen = playbook_id or ""
        if not chosen:
            if any(k in lower for k in ("库", "数据库", "rtdb", "sqlite", "巡检", "数据源", "db")):
                chosen = "datasource_check"
            elif any(k in lower for k in ("对比", "省油", "减柴", "compare", "diesel", "最优")):
                chosen = "diesel_compare"
            elif any(k in lower for k in ("安全", "告警", "备用", "构网", "诊断", "security", "audit")):
                chosen = "security_diagnosis"
            elif any(k in lower for k in ("压测", "暴雪", "骤降", "stress", "blizzard")):
                chosen = "blizzard_stress"
            else:
                chosen = "daily_briefing"

        ui_actions: list[dict[str, Any]] = []

        async def _exec_step(step_no: int, tool_name: str, args: dict[str, Any]):
            r = await invoke_harness_tool(tool_name, args)
            ctrl.steps.append(
                {
                    "time": _now_hhmmss(),
                    "tool": tool_name,
                    "text": r["summary"],
                    "ok": r["ok"],
                    "elapsed_ms": r["elapsed_ms"],
                }
            )
            self.sessions.update_run(rid, steps=ctrl.steps)
            return r

        if chosen == "datasource_check":
            yield {"event": "tool_start", "run_id": rid, "step": 1, "tool": "schedule_datasources_status", "arguments": {}, "risk_level": "read_only"}
            yield {"event": "tool_start", "run_id": rid, "step": 2, "tool": "schedule_system_overview", "arguments": {}, "risk_level": "read_only"}
            ds, ov = await asyncio.gather(
                invoke_harness_tool("schedule_datasources_status", {}),
                invoke_harness_tool("schedule_system_overview", {}),
            )
            for idx, (t_nm, res_item) in enumerate((("schedule_datasources_status", ds), ("schedule_system_overview", ov)), start=1):
                ctrl.steps.append({"time": _now_hhmmss(), "tool": t_nm, "text": res_item["summary"], "ok": res_item["ok"], "elapsed_ms": res_item["elapsed_ms"]})
                yield {"event": "tool_result", "run_id": rid, "step": idx, "tool": t_nm, "ok": res_item["ok"], "risk_level": "read_only", "elapsed_ms": res_item["elapsed_ms"], "summary": res_item["summary"]}
            self.sessions.update_run(rid, steps=ctrl.steps)

            report = _format_datasource_report(ds["data"], ov["data"])
            ui_actions.append({"type": "navigate", "target": "home", "label": "返回系统首页", "auto_open": False})

        elif chosen == "diesel_compare":
            mods = ("weekly", "daily", "intraday")
            for idx, mod in enumerate(mods, start=1):
                yield {"event": "tool_start", "run_id": rid, "step": idx, "tool": "schedule_mode_compare", "arguments": {"module": mod}, "risk_level": "read_only"}
            comp_results = await asyncio.gather(*(invoke_harness_tool("schedule_mode_compare", {"module": mod}) for mod in mods))
            comp_map: dict[str, Any] = {}
            for idx, (mod, r) in enumerate(zip(mods, comp_results), start=1):
                ctrl.steps.append({"time": _now_hhmmss(), "tool": "schedule_mode_compare", "text": r["summary"], "ok": r["ok"], "elapsed_ms": r["elapsed_ms"]})
                yield {"event": "tool_result", "run_id": rid, "step": idx, "tool": "schedule_mode_compare", "ok": r["ok"], "risk_level": "read_only", "elapsed_ms": r["elapsed_ms"], "summary": r["summary"]}
                comp_map[mod] = r["data"]
            self.sessions.update_run(rid, steps=ctrl.steps)
            report = _format_compare_report(comp_map)
            ui_actions.append({"type": "navigate", "target": "weekly/output?view=compare", "label": "周前评价对比", "auto_open": False})
            ui_actions.append({"type": "navigate", "target": "daily/output?view=compare", "label": "日前评价对比", "auto_open": False})

        elif chosen == "security_diagnosis":
            yield {"event": "tool_start", "run_id": rid, "step": 1, "tool": "schedule_system_overview", "arguments": {}, "risk_level": "read_only"}
            yield {"event": "tool_start", "run_id": rid, "step": 2, "tool": "schedule_runtime_state_get", "arguments": {}, "risk_level": "read_only"}
            ov, rt = await asyncio.gather(
                invoke_harness_tool("schedule_system_overview", {}),
                invoke_harness_tool("schedule_runtime_state_get", {}),
            )
            for idx, (t_nm, res_item) in enumerate((("schedule_system_overview", ov), ("schedule_runtime_state_get", rt)), start=1):
                ctrl.steps.append({"time": _now_hhmmss(), "tool": t_nm, "text": res_item["summary"], "ok": res_item["ok"], "elapsed_ms": res_item["elapsed_ms"]})
                yield {"event": "tool_result", "run_id": rid, "step": idx, "tool": t_nm, "ok": res_item["ok"], "risk_level": "read_only", "elapsed_ms": res_item["elapsed_ms"], "summary": res_item["summary"]}
            self.sessions.update_run(rid, steps=ctrl.steps)

            report = _format_security_report(ov["data"], rt["data"])
            ui_actions.append({"type": "navigate", "target": "system", "label": "打开整站大屏", "auto_open": False})
            ui_actions.append({"type": "navigate", "target": "intraday", "label": "打开日内大屏", "auto_open": False})

        elif chosen == "blizzard_stress":
            yield {"event": "tool_start", "run_id": rid, "step": 1, "tool": "schedule_mode_list", "arguments": {"module": "intraday"}, "risk_level": "read_only"}
            ml = await _exec_step(1, "schedule_mode_list", {"module": "intraday"})
            yield {"event": "tool_result", "run_id": rid, "step": 1, "tool": "schedule_mode_list", "ok": ml["ok"], "risk_level": "read_only", "elapsed_ms": ml["elapsed_ms"], "summary": ml["summary"]}

            modes = (ml["data"].get("modes") or []) if isinstance(ml["data"], dict) else []
            mode_cnt = len(modes)
            report = (
                "### 极地风电骤降压测就绪检查\n\n"
                f"- 当前 `intraday` 层级已有 **{mode_cnt}** 套计算模式。\n"
                "- 自动克隆隔离模式、改参 `wind_scale=0.80` 并运行多步 MILP 压测需要 **DeepSeek 规划引擎** 驱动。\n\n"
                "> 请点击弹窗右上角 **⚙ 设置** 填入 `DEEPSEEK_API_KEY`（或配置同名环境变量），即可自动执行克隆 → 改参 → 严密 MILP 求解 → 省油/安全对比全闭环。"
            )
            ui_actions.append({"type": "navigate", "target": "intraday/run", "label": "打开日内算法页", "auto_open": False})

        else:
            yield {"event": "tool_start", "run_id": rid, "step": 1, "tool": "schedule_system_overview", "arguments": {}, "risk_level": "read_only"}
            yield {"event": "tool_start", "run_id": rid, "step": 2, "tool": "schedule_runtime_state_get", "arguments": {}, "risk_level": "read_only"}
            ov, rt = await asyncio.gather(
                invoke_harness_tool("schedule_system_overview", {}),
                invoke_harness_tool("schedule_runtime_state_get", {}),
            )
            for idx, (t_nm, res_item) in enumerate((("schedule_system_overview", ov), ("schedule_runtime_state_get", rt)), start=1):
                ctrl.steps.append({"time": _now_hhmmss(), "tool": t_nm, "text": res_item["summary"], "ok": res_item["ok"], "elapsed_ms": res_item["elapsed_ms"]})
                yield {"event": "tool_result", "run_id": rid, "step": idx, "tool": t_nm, "ok": res_item["ok"], "risk_level": "read_only", "elapsed_ms": res_item["elapsed_ms"], "summary": res_item["summary"]}
            self.sessions.update_run(rid, steps=ctrl.steps)

            report = _format_briefing_report(ov["data"], rt["data"])
            ui_actions.append({"type": "navigate", "target": "weekly/output?view=compare", "label": "周前评价对比", "auto_open": False})
            ui_actions.append({"type": "navigate", "target": "system", "label": "整站大屏", "auto_open": False})

        # 消费运行中可能插入的补充指令并体现在报告尾部
        for steer_ev in self._drain_pending_steers(ctrl):
            yield steer_ev
        if ctrl.applied_steers:
            steer_lines = "\n".join(f"- ↳ {s['text']}" for s in ctrl.applied_steers)
            report += f"\n\n#### 附带补充/修正指令\n{steer_lines}"

        report += (
            "\n\n---\n"
            "*本地 Harness 工具直连模式（已读取站区真源数据）。在右上角 **⚙ 配置** 中填写 DeepSeek API Key 即可解锁全自由自然语言推理、自动压测编排与控机审批。*"
        )

        ctrl.content_parts.append(report)
        ctrl.ui_actions.extend(ui_actions)
        self.sessions.append_message(sid, "assistant", report, run_id=rid, meta={"mode": "local_harness", "playbook": chosen})
        self._finalize_run(ctrl, status="done", reply=report)

        yield {"event": "delta", "content": report}
        for act in ui_actions:
            yield {"event": "ui_action", "action": act}
        yield {"event": "done", "session_id": sid, "run_id": rid, "status": "completed", "mode": "local_harness"}


def _fmt_num(val: Any, digits: int = 1, suffix: str = "") -> str:
    if val is None:
        return "—"
    try:
        return f"{float(val):.{digits}f}{suffix}"
    except Exception:
        return str(val)


def _format_briefing_report(ov: Any, rt: Any) -> str:
    ov = ov if isinstance(ov, dict) else {}
    rt = rt if isinstance(rt, dict) else {}
    plans = ov.get("plans") or {}
    evals = ov.get("evaluations") or {}
    rows = []
    tier_map = [("weekly", "周前"), ("daily", "日前"), ("hourly", "日内")]
    eval_key_map = {"weekly": "weekly", "daily": "daily", "hourly": "intraday"}
    for key, label in tier_map:
        p = plans.get(key) or {}
        ev = evals.get(eval_key_map[key]) or {}
        sec = "通过" if p.get("security_passed") is True else ("告警" if p.get("security_passed") is False else "—")
        best = ev.get("best_mode_name") or ev.get("best_mode_id") or "—"
        rows.append(
            f"| {label} | `{p.get('plan_id') or '—'}` | {_fmt_num(p.get('renewable_penetration_pct'), 1, '%')} "
            f"| {_fmt_num(p.get('renewable_utilization_pct'), 1, '%')} | {_fmt_num(p.get('diesel_liters'), 1, ' L')} "
            f"| {_fmt_num(p.get('zero_diesel_ratio_pct'), 1, '%')} | {sec} | {best} |"
        )

    rt_state = rt.get("runtime_state") if isinstance(rt.get("runtime_state"), dict) else rt
    soc = None
    bat_map = rt_state.get("battery_soc")
    if isinstance(bat_map, dict) and bat_map:
        vals = [float(v) for v in bat_map.values()]
        avg_soc = sum(vals) / len(vals)
        soc = avg_soc * 100.0 if avg_soc <= 1.05 else avg_soc
    elif rt_state.get("bess_soc_pct") is not None:
        soc = rt_state.get("bess_soc_pct")

    h2 = None
    h2_map = rt_state.get("hydrogen_level_kg")
    if isinstance(h2_map, dict) and h2_map:
        h2 = sum(float(v) for v in h2_map.values())
    elif rt_state.get("h2_tank_kg") is not None:
        h2 = rt_state.get("h2_tank_kg")

    return (
        "### 南极秦岭站当前运行值班简报\n\n"
        "| 层级 | 计划编号 | 绿电渗透 | 消纳率 | 柴油消耗 | 零柴时段 | 安全校核 | 最优方案 |\n"
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |\n"
        + "\n".join(rows)
        + f"\n\n- **实时能量初态**：储能 SOC `{_fmt_num(soc, 1, '%')}` · 储氢余量 `{_fmt_num(h2, 1, ' kg')}`"
        + f"\n- **可用求解器**：`{', '.join(k for k, v in (ov.get('solvers') or {}).items() if isinstance(v, dict) and v.get('available')) or 'highs'}`"
    )


def _format_security_report(ov: Any, rt: Any) -> str:
    ov = ov if isinstance(ov, dict) else {}
    plans = ov.get("plans") or {}
    rows = []
    alerts: list[str] = []
    for key, label in [("weekly", "周前"), ("daily", "日前"), ("hourly", "日内")]:
        p = plans.get(key) or {}
        passed = p.get("security_passed")
        viols = p.get("security_violations") or []
        status = "通过" if passed is True else ("存在告警" if passed is False else "未求解")
        rows.append(
            f"| {label} | {status} | {_fmt_num(p.get('min_reserve_slack_kw'), 1, ' kW')} "
            f"| {_fmt_num(p.get('min_grid_forming_slack_kw'), 1, ' kW')} | {len(viols)} |"
        )
        for v in viols[:3]:
            alerts.append(f"- `{label}`：{v}")

    body = (
        "### 孤岛安全边界与裕度诊断\n\n"
        "| 层级 | 校核结果 | 最小旋转备用裕度 | 最小构网裕度 | 告警数 |\n"
        "| :--- | :---: | :---: | :---: | :---: |\n"
        + "\n".join(rows)
    )
    if alerts:
        body += "\n\n**需关注告警项**\n" + "\n".join(alerts)
    else:
        body += "\n\n- 当前各已求解层级安全校核均无越限告警。"
    return body


def _format_compare_report(comp_map: dict[str, Any]) -> str:
    rows = []
    labels = {"weekly": "周前", "daily": "日前", "intraday": "日内"}
    for mod in ("weekly", "daily", "intraday"):
        data = comp_map.get(mod) if isinstance(comp_map.get(mod), dict) else {}
        items = data.get("rows") or data.get("modes") or []
        valid = [r for r in items if isinstance(r, dict) and r.get("status") not in (None, "not_run", "failed")]
        best_name = data.get("best_mode_name") or data.get("best_mode_id") or "—"
        best_fuel = None
        best_save = None
        for r in valid:
            if r.get("mode_id") == data.get("best_mode_id") or r.get("name") == best_name:
                best_fuel = r.get("diesel_liters")
                best_save = r.get("saving_vs_baseline_pct") or r.get("diesel_saved_pct")
                break
        rows.append(
            f"| {labels[mod]} | {len(valid)}/{len(items)} | {best_name} "
            f"| {_fmt_num(best_fuel, 1, ' L')} | {_fmt_num(best_save, 1, '%')} |"
        )
    return (
        "### 三层多模式减柴横向评价汇总\n\n"
        "| 层级 | 有效方案 | 最优节油模式 | 最优柴油消耗 | 相对基准节油 |\n"
        "| :--- | :---: | :--- | :---: | :---: |\n"
        + "\n".join(rows)
    )


def _format_datasource_report(ds: Any, ov: Any) -> str:
    ds = ds if isinstance(ds, dict) else {}
    ov = ov if isinstance(ov, dict) else {}
    dbs = ds.get("databases") or ds.get("sources") or ds
    rows = []
    if isinstance(dbs, dict):
        for name, info in dbs.items():
            if not isinstance(info, dict) or ("path" not in info and "exists" not in info):
                continue
            ok = "在线" if info.get("exists", info.get("ok", True)) else "离线"
            tbls = info.get("tables")
            tbl_cnt = len(tbls) if isinstance(tbls, list) else info.get("table_count", "—")
            lbl = info.get("database_label") or info.get("database_name") or name
            rows.append(f"| `{name}` ({lbl}) | {ok} | {tbl_cnt} | `{info.get('path', '—')}` |")
    elif isinstance(dbs, list):
        for info in dbs:
            if not isinstance(info, dict):
                continue
            ok = "在线" if info.get("exists", info.get("ok", True)) else "离线"
            tbls = info.get("tables")
            tbl_cnt = len(tbls) if isinstance(tbls, list) else info.get("table_count", "—")
            rows.append(
                f"| `{info.get('key') or info.get('name') or '—'}` | {ok} "
                f"| {tbl_cnt} | `{info.get('path', '—')}` |"
            )
    solvers = ov.get("solvers") or {}
    solver_line = ", ".join(
        f"`{k}`({'可用' if isinstance(v, dict) and v.get('available') else '未装'})"
        for k, v in solvers.items()
    )
    return (
        "### 五大 RTDB/SQLite 库源与求解器巡检\n\n"
        "| 数据库 | 状态 | 表数量 | 路径 |\n"
        "| :--- | :---: | :---: | :--- |\n"
        + ("\n".join(rows) if rows else "| — | — | — | 未返回库源列表 |")
        + f"\n\n- **MILP 求解器**：{solver_line or '—'}"
    )
