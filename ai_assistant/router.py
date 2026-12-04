"""AI 助手 FastAPI 路由：多用户隔离（≥50 并发 client_id）、配置管理、指令账本、实时 Steer 与高危审批。"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .config import (
    AIConfigUpdate,
    public_ai_config,
    save_ai_config,
    test_deepseek_connection,
)
from .harness import AgentHarness, QUICK_PLAYBOOKS
from .session_store import normalize_client_id
from .tools_bridge import list_tool_catalog

router = APIRouter(prefix="/api/ai", tags=["ai-assistant"])
harness = AgentHarness()


def _resolve_client_id(header_cid: str | None, query_or_body_cid: str | None = None) -> str:
    """统一提取并规范化多用户隔离标识（优先 X-AI-Client-Id 请求头，兼容 query/body）。"""
    return normalize_client_id(header_cid or query_or_body_cid or "default")


class ChatStreamRequest(BaseModel):
    """前端发起 AI 对话的请求体。"""

    message: str = Field(..., min_length=1, max_length=6000)
    display_title: str | None = None
    session_id: str | None = None
    client_id: str | None = None
    model: str | None = None
    playbook_id: str | None = None
    page_context: dict[str, Any] = Field(default_factory=dict)


class ApprovalRequest(BaseModel):
    """人工审批高危写/控机工具的请求体。"""

    approval_id: str = Field(..., min_length=1)
    approved: bool
    client_id: str | None = None
    model: str | None = None
    page_context: dict[str, Any] = Field(default_factory=dict)


class ConfigTestRequest(BaseModel):
    """DeepSeek API 连通性探测请求体。"""

    api_key: str | None = None
    base_url: str | None = None
    model: str | None = None


class SteerRequest(BaseModel):
    """向正在运行的指令注入补充/修正指令的请求体。"""

    text: str = Field(..., min_length=1, max_length=3000)
    client_id: str | None = None


class BatchDeleteRunsRequest(BaseModel):
    """批量删除历史指令请求体（仅作用于当前 client_id 名下非运行中记录）。"""

    run_ids: list[str] = Field(default_factory=list)
    clear_all: bool = False
    client_id: str | None = None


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


@router.get("/status")
def get_ai_runtime_status(
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
    client_id: str | None = Query(default=None),
) -> dict[str, Any]:
    """查询全站并发活跃任务数与当前客户端活跃态。"""
    cid = _resolve_client_id(x_ai_client_id, client_id)
    return harness.active_status(cid)


@router.get("/config")
def get_ai_config() -> dict[str, Any]:
    return {
        **public_ai_config(harness.config_path),
        "playbooks": QUICK_PLAYBOOKS,
    }


@router.put("/config")
def update_ai_config(req: AIConfigUpdate) -> dict[str, Any]:
    save_ai_config(req, harness.config_path)
    return {
        **public_ai_config(harness.config_path),
        "playbooks": QUICK_PLAYBOOKS,
    }


@router.post("/config/test")
async def test_ai_config(req: ConfigTestRequest) -> dict[str, Any]:
    return await test_deepseek_connection(
        api_key=req.api_key,
        base_url=req.base_url,
        model=req.model,
        path=harness.config_path,
    )


@router.get("/tools")
async def get_ai_tools() -> dict[str, Any]:
    catalog = await list_tool_catalog()
    return {
        "count": len(catalog),
        "high_risk_count": sum(1 for item in catalog if item.get("high_risk")),
        "tools": catalog,
    }


# =============================================================================
# 指令级运行账本（严格按 client_id 隔离，支持 ≥50 人独立并发交互零冲突）
# =============================================================================


@router.get("/runs")
def list_ai_runs(
    keyword: str = "",
    status: str = "all",
    session_id: str | None = None,
    limit: int = 80,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
    client_id: str | None = Query(default=None),
) -> dict[str, Any]:
    """查询当前用户（client_id）的历史指令清单。"""
    cid = _resolve_client_id(x_ai_client_id, client_id)
    items = harness.sessions.list_runs(
        client_id=cid,
        keyword=keyword,
        status=status,
        session_id=session_id,
        limit=limit,
    )
    return {"client_id": cid, "count": len(items), "runs": items}


@router.get("/runs/{run_id}")
def get_ai_run_detail(
    run_id: str,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
    client_id: str | None = Query(default=None),
) -> dict[str, Any]:
    """获取当前用户单条指令的完整步骤轨迹、插队列表与最终结果。"""
    cid = _resolve_client_id(x_ai_client_id, client_id)
    rec = harness.sessions.get_run(run_id, client_id=cid)
    if not rec:
        raise HTTPException(status_code=404, detail=f"历史指令不存在: {run_id}")
    return {"run": rec}


@router.delete("/runs/{run_id}")
def delete_single_ai_run(
    run_id: str,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
    client_id: str | None = Query(default=None),
) -> dict[str, Any]:
    """定点删除当前用户的单条历史指令（执行中的指令受保护拒绝删除）。"""
    cid = _resolve_client_id(x_ai_client_id, client_id)
    rec = harness.sessions.get_run(run_id, client_id=cid)
    if not rec:
        raise HTTPException(status_code=404, detail=f"历史指令不存在: {run_id}")
    if rec.get("status") == "working":
        raise HTTPException(status_code=409, detail="正在执行中的指令无法删除，请先中止")
    return harness.sessions.delete_runs([run_id], client_id=cid)


@router.post("/runs/batch-delete")
def batch_delete_ai_runs(
    req: BatchDeleteRunsRequest,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
) -> dict[str, Any]:
    """批量删除当前用户的筛选结果，或清空当前用户的全部非运行中历史指令。"""
    cid = _resolve_client_id(x_ai_client_id, req.client_id)
    if req.clear_all:
        return harness.sessions.delete_runs(None, client_id=cid)
    return harness.sessions.delete_runs(req.run_ids, client_id=cid)


@router.delete("/runs")
def clear_all_ai_runs(
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
    client_id: str | None = Query(default=None),
) -> dict[str, Any]:
    """清空当前用户的全部非运行中历史指令。"""
    cid = _resolve_client_id(x_ai_client_id, client_id)
    return harness.sessions.delete_runs(None, client_id=cid)


@router.post("/runs/{run_id}/steer")
def steer_running_ai_run(
    run_id: str,
    req: SteerRequest,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
) -> dict[str, Any]:
    """向当前用户正在执行的指令实时插入补充/修正指令。"""
    cid = _resolve_client_id(x_ai_client_id, req.client_id)
    return harness.steer_run(run_id, req.text, client_id=cid)


@router.post("/runs/{run_id}/cancel")
def cancel_running_ai_run(
    run_id: str,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
    client_id: str | None = Query(default=None),
) -> dict[str, Any]:
    """优雅中止当前用户正在执行的指令。"""
    cid = _resolve_client_id(x_ai_client_id, client_id)
    return harness.cancel_run(run_id, client_id=cid)


# =============================================================================
# 会话管理与 SSE 流式对话 / 审批（全部严格按 client_id 隔离）
# =============================================================================


@router.get("/sessions")
def list_ai_sessions(
    limit: int = 30,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
    client_id: str | None = Query(default=None),
) -> dict[str, Any]:
    cid = _resolve_client_id(x_ai_client_id, client_id)
    return {"client_id": cid, "sessions": harness.sessions.list_sessions(client_id=cid, limit=limit)}


@router.get("/sessions/{session_id}")
def get_ai_session_detail(
    session_id: str,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
    client_id: str | None = Query(default=None),
) -> dict[str, Any]:
    cid = _resolve_client_id(x_ai_client_id, client_id)
    sess = harness.sessions.get_session(session_id, client_id=cid)
    if not sess:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    return {
        "session": sess,
        "messages": harness.sessions.get_messages(session_id),
        "pending_approvals": harness.sessions.list_pending_approvals(session_id, client_id=cid),
    }


@router.delete("/sessions/{session_id}")
def delete_ai_session(
    session_id: str,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
    client_id: str | None = Query(default=None),
) -> dict[str, Any]:
    cid = _resolve_client_id(x_ai_client_id, client_id)
    deleted = harness.sessions.delete_session(session_id, client_id=cid)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    return {"deleted": True, "session_id": session_id}


@router.post("/chat/stream")
async def chat_stream(
    req: ChatStreamRequest,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
) -> StreamingResponse:
    cid = _resolve_client_id(x_ai_client_id, req.client_id)
    stream = harness.run_chat_stream(
        session_id=req.session_id,
        client_id=cid,
        message=req.message,
        display_title=req.display_title,
        model=req.model,
        page_context=req.page_context,
        playbook_id=req.playbook_id,
    )
    return StreamingResponse(_encode_sse(stream), media_type="text/event-stream", headers=_sse_headers())


@router.post("/sessions/{session_id}/approve")
async def approve_high_risk_tool(
    session_id: str,
    req: ApprovalRequest,
    x_ai_client_id: str | None = Header(default=None, alias="X-AI-Client-Id"),
) -> StreamingResponse:
    cid = _resolve_client_id(x_ai_client_id, req.client_id)
    stream = harness.resume_approval_stream(
        session_id=session_id,
        client_id=cid,
        approval_id=req.approval_id,
        approved=req.approved,
        model=req.model,
        page_context=req.page_context,
    )
    return StreamingResponse(_encode_sse(stream), media_type="text/event-stream", headers=_sse_headers())
