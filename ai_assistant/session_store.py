"""AI 助手多会话与高危审批挂起状态的 SQLite 持久化存储。"""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_SESSIONS_DB = Path(__file__).resolve().parents[1] / "data" / "ai_sessions.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AISessionStore:
    """线程安全的轻量 SQLite 会话存储，支持多会话历史、工具轨迹与审批暂停恢复。"""

    def __init__(self, db_path: Path | str = DEFAULT_SESSIONS_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS ai_sessions (
                    session_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    model TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS ai_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL DEFAULT '',
                    reasoning TEXT NOT NULL DEFAULT '',
                    tool_calls_json TEXT,
                    tool_call_id TEXT,
                    tool_name TEXT,
                    meta_json TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES ai_sessions(session_id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_ai_messages_sid ON ai_messages(session_id, id);
                CREATE TABLE IF NOT EXISTS ai_pending_approvals (
                    approval_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    tool_call_id TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    arguments_json TEXT NOT NULL,
                    target TEXT NOT NULL DEFAULT '',
                    impact TEXT NOT NULL DEFAULT '',
                    context_json TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    resolved_at TEXT,
                    FOREIGN KEY (session_id) REFERENCES ai_sessions(session_id) ON DELETE CASCADE
                );
                """
            )

    def ensure_session(self, session_id: str | None, model: str, title: str = "新对话") -> dict[str, Any]:
        """获取已有会话或创建新会话。"""
        sid = (session_id or "").strip() or f"ai-{uuid.uuid4().hex[:10]}"
        now = _utc_now()
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM ai_sessions WHERE session_id = ?", (sid,)).fetchone()
            if row:
                return dict(row)
            clean_title = (title or "新对话").strip()[:48] or "新对话"
            conn.execute(
                "INSERT INTO ai_sessions (session_id, title, model, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (sid, clean_title, model, now, now),
            )
            return {
                "session_id": sid,
                "title": clean_title,
                "model": model,
                "created_at": now,
                "updated_at": now,
            }

    def touch_session(self, session_id: str, *, title: str | None = None, model: str | None = None) -> None:
        now = _utc_now()
        with self._lock, self._connect() as conn:
            if title is not None and model is not None:
                conn.execute(
                    "UPDATE ai_sessions SET title = ?, model = ?, updated_at = ? WHERE session_id = ?",
                    (title[:48], model, now, session_id),
                )
            elif title is not None:
                conn.execute(
                    "UPDATE ai_sessions SET title = ?, updated_at = ? WHERE session_id = ?",
                    (title[:48], now, session_id),
                )
            elif model is not None:
                conn.execute(
                    "UPDATE ai_sessions SET model = ?, updated_at = ? WHERE session_id = ?",
                    (model, now, session_id),
                )
            else:
                conn.execute("UPDATE ai_sessions SET updated_at = ? WHERE session_id = ?", (now, session_id))

    def list_sessions(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT s.*, COUNT(m.id) AS message_count
                FROM ai_sessions s
                LEFT JOIN ai_messages m ON s.session_id = m.session_id AND m.role IN ('user', 'assistant')
                GROUP BY s.session_id
                ORDER BY s.updated_at DESC
                LIMIT ?
                """,
                (max(1, min(100, int(limit))),),
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_session(self, session_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM ai_sessions WHERE session_id = ?", (session_id,))
            return cur.rowcount > 0

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str = "",
        *,
        reasoning: str = "",
        tool_calls: list[dict[str, Any]] | None = None,
        tool_call_id: str | None = None,
        tool_name: str | None = None,
        meta: dict[str, Any] | None = None,
    ) -> int:
        now = _utc_now()
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO ai_messages (
                    session_id, role, content, reasoning, tool_calls_json,
                    tool_call_id, tool_name, meta_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    role,
                    content or "",
                    reasoning or "",
                    json.dumps(tool_calls, ensure_ascii=False) if tool_calls else None,
                    tool_call_id,
                    tool_name,
                    json.dumps(meta, ensure_ascii=False) if meta else None,
                    now,
                ),
            )
            conn.execute("UPDATE ai_sessions SET updated_at = ? WHERE session_id = ?", (now, session_id))
            return int(cur.lastrowid or 0)

    def get_messages(self, session_id: str, limit: int = 120) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM (
                    SELECT * FROM ai_messages
                    WHERE session_id = ?
                    ORDER BY id DESC
                    LIMIT ?
                ) sub ORDER BY id ASC
                """,
                (session_id, max(1, min(500, int(limit)))),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            item = dict(r)
            item["tool_calls"] = json.loads(item["tool_calls_json"]) if item.get("tool_calls_json") else None
            item["meta"] = json.loads(item["meta_json"]) if item.get("meta_json") else None
            item.pop("tool_calls_json", None)
            item.pop("meta_json", None)
            out.append(item)
        return out

    def create_pending_approval(
        self,
        session_id: str,
        tool_call_id: str,
        tool_name: str,
        arguments: dict[str, Any],
        target: str,
        impact: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        approval_id = f"apr-{uuid.uuid4().hex[:10]}"
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ai_pending_approvals (
                    approval_id, session_id, tool_call_id, tool_name,
                    arguments_json, target, impact, context_json, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    approval_id,
                    session_id,
                    tool_call_id,
                    tool_name,
                    json.dumps(arguments, ensure_ascii=False),
                    target,
                    impact,
                    json.dumps(context or {}, ensure_ascii=False),
                    now,
                ),
            )
        return {
            "approval_id": approval_id,
            "session_id": session_id,
            "tool_call_id": tool_call_id,
            "tool_name": tool_name,
            "arguments": arguments,
            "target": target,
            "impact": impact,
            "context": context or {},
            "status": "pending",
            "created_at": now,
        }

    def get_pending_approval(self, approval_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM ai_pending_approvals WHERE approval_id = ?",
                (approval_id,),
            ).fetchone()
        if not row:
            return None
        item = dict(row)
        item["arguments"] = json.loads(item.pop("arguments_json") or "{}")
        item["context"] = json.loads(item.pop("context_json") or "{}")
        return item

    def list_pending_approvals(self, session_id: str) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM ai_pending_approvals WHERE session_id = ? AND status = 'pending' ORDER BY created_at ASC",
                (session_id,),
            ).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["arguments"] = json.loads(item.pop("arguments_json") or "{}")
            item["context"] = json.loads(item.pop("context_json") or "{}")
            out.append(item)
        return out

    def resolve_approval(self, approval_id: str, status: str) -> None:
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE ai_pending_approvals SET status = ?, resolved_at = ? WHERE approval_id = ?",
                (status, now, approval_id),
            )
