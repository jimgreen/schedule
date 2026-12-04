"""AI 助手 FastAPI 路由：提供配置管理、连通性测试、会话管理、SSE 流式对话与高危操作人工审批接口。"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .config import (
    AIConfigUpdate,
    public_ai_config,
    save_ai_config,
    test_deepseek_connection,
)
from .harness import AgentHarness, QUICK_PLAYBOOKS
from .tools_bridge import list_tool_catalog

router = APIRouter(prefix="/api/ai", tags=["ai-assistant"])
harness = AgentHarness()


class ChatStreamRequest(BaseModel):
    """前端发起 AI 对话的请求体。"""

    message: str = Field(..., min_length=1, max_length=6000)
    session_id: str | None = None
    model: str | None = None
    playbook_id: str | None = None
    page_context: dict[str, Any] = Field(default_factory=dict)


class ApprovalRequest(BaseModel):
    """人工审批高危写/控机工具的请求体。"""

    approval_id: str = Field(..., min_length=1)
    approved: bool
    model: str | None = None
    page_context: dict[str, Any] = Field(default_factory=dict)


class ConfigTestRequest(BaseModel):
    """DeepSeek API 连通性探测请求体（可传入未保存的临时 Key 做验证）。"""

    api_key: str | None = None
    base_url: str | None = None
    model: str | None = None


def _sse_headers() -> dict[str, str]:
    return {
        "Cache-Control": "no-cache, no-transform",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }


async def _encode_sse(events: AsyncIterator[dict[str, Any]]) -> AsyncIterator[str]:
    try:
        async for ev in events:
            ev_name = str(ev.get("event") or "message")
            payload = json.dumps(ev, ensure_ascii=False, default=str)
            yield f"event: {ev_name}\ndata: {payload}\n\n"
    except Exception as exc:
        err = json.dumps({"event": "error", "detail": str(exc)}, ensure_ascii=False)
        yield f"event: error\ndata: {err}\n\n"


@router.get("/config")
def get_ai_config() -> dict[str, Any]:
    """查询 DeepSeek 配置状态（密钥脱敏）、可用模型与快捷场景清单。"""
    return {
        **public_ai_config(harness.config_path),
        "playbooks": QUICK_PLAYBOOKS,
    }


@router.put("/config")
def update_ai_config(req: AIConfigUpdate) -> dict[str, Any]:
    """保存 DeepSeek API Key / Base URL / 模型与 Harness 步数配置。"""
    save_ai_config(req, harness.config_path)
    return {
        **public_ai_config(harness.config_path),
        "playbooks": QUICK_PLAYBOOKS,
    }


@router.post("/config/test")
async def test_ai_config(req: ConfigTestRequest) -> dict[str, Any]:
    """测试 DeepSeek API 连通性与密钥有效性。"""
    return await test_deepseek_connection(
        api_key=req.api_key,
        base_url=req.base_url,
        model=req.model,
        path=harness.config_path,
    )


@router.get("/tools")
async def get_ai_tools() -> dict[str, Any]:
    """列出 Harness 已挂载的全部 MCP 调度工具与风险分级。"""
    catalog = await list_tool_catalog()
    return {
        "count": len(catalog),
        "high_risk_count": sum(1 for item in catalog if item.get("high_risk")),
        "tools": catalog,
    }


@router.get("/sessions")
def list_ai_sessions(limit: int = 30) -> dict[str, Any]:
    """获取历史对话会话列表。"""
    return {"sessions": harness.sessions.list_sessions(limit=limit)}


@router.get("/sessions/{session_id}")
def get_ai_session_detail(session_id: str) -> dict[str, Any]:
    """获取指定会话的完整消息与待处理审批项。"""
    sessions = {s["session_id"]: s for s in harness.sessions.list_sessions(limit=100)}
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    return {
        "session": sessions[session_id],
        "messages": harness.sessions.get_messages(session_id),
        "pending_approvals": harness.sessions.list_pending_approvals(session_id),
    }


@router.delete("/sessions/{session_id}")
def delete_ai_session(session_id: str) -> dict[str, Any]:
    """删除指定会话及其消息记录。"""
    deleted = harness.sessions.delete_session(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    return {"deleted": True, "session_id": session_id}


@router.post("/chat/stream")
async def chat_stream(req: ChatStreamRequest) -> StreamingResponse:
    """SSE 流式对话与多步 Agent Harness 工具编排接口。"""
    stream = harness.run_chat_stream(
        session_id=req.session_id,
        message=req.message,
        model=req.model,
        page_context=req.page_context,
        playbook_id=req.playbook_id,
    )
    return StreamingResponse(_encode_sse(stream), media_type="text/event-stream", headers=_sse_headers())


@router.post("/sessions/{session_id}/approve")
async def approve_high_risk_tool(session_id: str, req: ApprovalRequest) -> StreamingResponse:
    """人工审批高危写/控机工具并流式续跑 Agent Harness。"""
    stream = harness.resume_approval_stream(
        session_id=session_id,
        approval_id=req.approval_id,
        approved=req.approved,
        model=req.model,
        page_context=req.page_context,
    )
    return StreamingResponse(_encode_sse(stream), media_type="text/event-stream", headers=_sse_headers())
