"""AI 助手多用户隔离（client_id）、指令运行账本（ai_runs）与高危审批挂起状态的 SQLite 持久化存储。"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_SESSIONS_DB = Path(__file__).resolve().parents[1] / "data" / "ai_sessions.db"
_CLIENT_ID_RE = re.compile(r"[^A-Za-z0-9_-]+")


def normalize_client_id(raw: str | None) -> str:
    """规范化多用户隔离标识，防止非法字符或空值导致串台。"""
    cleaned = _CLIENT_ID_RE.sub("", str(raw or "").strip())[:48]
    return cleaned or "default"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_loads(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


class AISessionStore:
    """线程安全、支持 ≥10 人并发读写的 SQLite 存储（按 client_id 严格隔离历史、会话、插队与审批）。"""

    def __init__(self, db_path: Path | str = DEFAULT_SESSIONS_DB) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=30000;")
        conn.execute("PRAGMA cache_size=-16000;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS ai_sessions (
                    session_id TEXT PRIMARY KEY,
                    client_id TEXT NOT NULL DEFAULT 'default',
                    title TEXT NOT NULL,
                    model TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS ai_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    run_id TEXT,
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
                    client_id TEXT NOT NULL DEFAULT 'default',
                    run_id TEXT,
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
                CREATE TABLE IF NOT EXISTS ai_runs (
                    run_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    client_id TEXT NOT NULL DEFAULT 'default',
                    prompt TEXT NOT NULL,
                    display_title TEXT NOT NULL DEFAULT '',
                    model TEXT NOT NULL DEFAULT '',
                    mode TEXT NOT NULL DEFAULT 'deepseek',
                    status TEXT NOT NULL DEFAULT 'working',
                    steers_json TEXT NOT NULL DEFAULT '[]',
                    steps_json TEXT NOT NULL DEFAULT '[]',
                    reasoning TEXT NOT NULL DEFAULT '',
                    reply TEXT NOT NULL DEFAULT '',
                    ui_actions_json TEXT NOT NULL DEFAULT '[]',
                    usage_json TEXT NOT NULL DEFAULT '{}',
                    error TEXT NOT NULL DEFAULT '',
                    elapsed_ms REAL NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES ai_sessions(session_id) ON DELETE CASCADE
                );
                """
            )
            # 平滑迁移旧版数据库（自动补齐缺失列）
            for tbl, col_def in (
                ("ai_sessions", ("client_id", "TEXT NOT NULL DEFAULT 'default'")),
                ("ai_messages", ("run_id", "TEXT")),
                ("ai_pending_approvals", ("run_id", "TEXT")),
                ("ai_pending_approvals", ("client_id", "TEXT NOT NULL DEFAULT 'default'")),
                ("ai_runs", ("client_id", "TEXT NOT NULL DEFAULT 'default'")),
            ):
                cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()}
                if col_def[0] not in cols:
                    conn.execute(f"ALTER TABLE {tbl} ADD COLUMN {col_def[0]} {col_def[1]}")

            conn.executescript(
                """
                CREATE INDEX IF NOT EXISTS idx_ai_sessions_client ON ai_sessions(client_id, updated_at DESC);
                CREATE INDEX IF NOT EXISTS idx_ai_messages_run ON ai_messages(run_id);
                CREATE INDEX IF NOT EXISTS idx_ai_runs_client_created ON ai_runs(client_id, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_ai_runs_sid ON ai_runs(session_id, created_at DESC);
                """
            )

    # =========================================================================
    # A. 多用户隔离会话管理
    # =========================================================================

    def ensure_session(
        self,
        session_id: str | None,
        model: str,
        title: str = "新对话",
        *,
        client_id: str = "default",
    ) -> dict[str, Any]:
        cid = normalize_client_id(client_id)
        sid = (session_id or "").strip() or f"ai-{uuid.uuid4().hex[:10]}"
        now = _utc_now()
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM ai_sessions WHERE session_id = ?", (sid,)).fetchone()
            if row:
                # 严防跨用户复用到他人 session_id：归属不符时自动为其新建隔离会话
                if row["client_id"] == cid:
                    return dict(row)
                sid = f"ai-{uuid.uuid4().hex[:10]}"
            clean_title = (title or "新对话").strip()[:48] or "新对话"
            conn.execute(
                "INSERT INTO ai_sessions (session_id, client_id, title, model, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (sid, cid, clean_title, model, now, now),
            )
            return {
                "session_id": sid,
                "client_id": cid,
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

    def get_session(self, session_id: str, *, client_id: str | None = None) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            if client_id is not None:
                row = conn.execute(
                    "SELECT * FROM ai_sessions WHERE session_id = ? AND client_id = ?",
                    (session_id, normalize_client_id(client_id)),
                ).fetchone()
            else:
                row = conn.execute("SELECT * FROM ai_sessions WHERE session_id = ?", (session_id,)).fetchone()
        return dict(row) if row else None

    def list_sessions(self, *, client_id: str = "default", limit: int = 30) -> list[dict[str, Any]]:
        cid = normalize_client_id(client_id)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT s.*, COUNT(m.id) AS message_count
                FROM ai_sessions s
                LEFT JOIN ai_messages m ON s.session_id = m.session_id AND m.role IN ('user', 'assistant')
                WHERE s.client_id = ?
                GROUP BY s.session_id
                ORDER BY s.updated_at DESC
                LIMIT ?
                """,
                (cid, max(1, min(100, int(limit)))),
            ).fetchall()
            return [dict(r) for r in rows]

    def delete_session(self, session_id: str, *, client_id: str = "default") -> bool:
        cid = normalize_client_id(client_id)
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM ai_sessions WHERE session_id = ? AND client_id = ?",
                (session_id, cid),
            )
            return cur.rowcount > 0

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str = "",
        *,
        run_id: str | None = None,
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
                    session_id, run_id, role, content, reasoning, tool_calls_json,
                    tool_call_id, tool_name, meta_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    run_id,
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
            item["tool_calls"] = _safe_loads(item.pop("tool_calls_json", None), None)
            item["meta"] = _safe_loads(item.pop("meta_json", None), None)
            out.append(item)
        return out

    # =========================================================================
    # B. 指令级运行账本（严格按 client_id 隔离）
    # =========================================================================

    def _hydrate_run(self, row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        d = dict(row)
        d["steers"] = _safe_loads(d.pop("steers_json", None), [])
        d["steps"] = _safe_loads(d.pop("steps_json", None), [])
        d["ui_actions"] = _safe_loads(d.pop("ui_actions_json", None), [])
        d["usage"] = _safe_loads(d.pop("usage_json", None), {})
        return d

    def create_run(
        self,
        *,
        session_id: str,
        client_id: str = "default",
        prompt: str,
        display_title: str = "",
        model: str = "",
        mode: str = "deepseek",
        run_id: str | None = None,
    ) -> dict[str, Any]:
        cid = normalize_client_id(client_id)
        rid = (run_id or "").strip() or f"run-{uuid.uuid4().hex[:10]}"
        now = _utc_now()
        title = (display_title or prompt).strip().replace("\n", " ")[:60]
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ai_runs (
                    run_id, session_id, client_id, prompt, display_title, model, mode, status,
                    steers_json, steps_json, reasoning, reply, ui_actions_json, usage_json,
                    error, elapsed_ms, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'working', '[]', '[]', '', '', '[]', '{}', '', 0, ?, ?)
                """,
                (rid, session_id, cid, prompt, title, model, mode, now, now),
            )
            row = conn.execute("SELECT * FROM ai_runs WHERE run_id = ?", (rid,)).fetchone()
        return self._hydrate_run(row)

    def update_run(
        self,
        run_id: str,
        *,
        status: str | None = None,
        steers: list[dict[str, Any]] | None = None,
        steps: list[dict[str, Any]] | None = None,
        reasoning: str | None = None,
        reply: str | None = None,
        ui_actions: list[dict[str, Any]] | None = None,
        usage: dict[str, Any] | None = None,
        error: str | None = None,
        elapsed_ms: float | None = None,
    ) -> dict[str, Any] | None:
        sets: list[str] = ["updated_at = ?"]
        vals: list[Any] = [_utc_now()]
        if status is not None:
            sets.append("status = ?")
            vals.append(status)
        if steers is not None:
            sets.append("steers_json = ?")
            vals.append(json.dumps(steers, ensure_ascii=False))
        if steps is not None:
            sets.append("steps_json = ?")
            vals.append(json.dumps(steps, ensure_ascii=False))
        if reasoning is not None:
            sets.append("reasoning = ?")
            vals.append(reasoning)
        if reply is not None:
            sets.append("reply = ?")
            vals.append(reply)
        if ui_actions is not None:
            sets.append("ui_actions_json = ?")
            vals.append(json.dumps(ui_actions, ensure_ascii=False))
        if usage is not None:
            sets.append("usage_json = ?")
            vals.append(json.dumps(usage, ensure_ascii=False))
        if error is not None:
            sets.append("error = ?")
            vals.append(error)
        if elapsed_ms is not None:
            sets.append("elapsed_ms = ?")
            vals.append(float(elapsed_ms))
        vals.append(run_id)
        with self._lock, self._connect() as conn:
            conn.execute(f"UPDATE ai_runs SET {', '.join(sets)} WHERE run_id = ?", vals)
            row = conn.execute("SELECT * FROM ai_runs WHERE run_id = ?", (run_id,)).fetchone()
        return self._hydrate_run(row) if row else None

    def get_run(self, run_id: str, *, client_id: str | None = None) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            if client_id is not None:
                row = conn.execute(
                    "SELECT * FROM ai_runs WHERE run_id = ? AND client_id = ?",
                    (run_id, normalize_client_id(client_id)),
                ).fetchone()
            else:
                row = conn.execute("SELECT * FROM ai_runs WHERE run_id = ?", (run_id,)).fetchone()
        return self._hydrate_run(row) if row else None

    def list_runs(
        self,
        *,
        client_id: str = "default",
        keyword: str = "",
        status: str = "all",
        session_id: str | None = None,
        limit: int = 80,
    ) -> list[dict[str, Any]]:
        cid = normalize_client_id(client_id)
        where: list[str] = ["client_id = ?"]
        params: list[Any] = [cid]
        if session_id:
            where.append("session_id = ?")
            params.append(session_id)
        if status and status != "all":
            where.append("status = ?")
            params.append(status)
        kw = (keyword or "").strip().lower()
        if kw:
            like = f"%{kw}%"
            where.append(
                "(LOWER(prompt) LIKE ? OR LOWER(display_title) LIKE ? OR LOWER(reply) LIKE ? OR LOWER(steers_json) LIKE ?)"
            )
            params.extend([like, like, like, like])
        sql = f"SELECT * FROM ai_runs WHERE {' AND '.join(where)} ORDER BY created_at DESC LIMIT ?"
        params.append(max(1, min(300, int(limit))))

        # WAL 模式下只读查询无需争抢全局写锁，支持 50+ 用户高并发秒级刷新历史栏
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            item = self._hydrate_run(r)
            item["reply_preview"] = (item.get("reply") or "")[:220]
            out.append(item)
        return out

    def delete_runs(self, run_ids: list[str] | None = None, *, client_id: str = "default") -> dict[str, Any]:
        """仅删除当前 client_id 名下的历史指令（保护运行中任务，绝不波及其他在线用户）。"""
        cid = normalize_client_id(client_id)
        deleted_ids: list[str] = []
        skipped_working: list[str] = []
        with self._lock, self._connect() as conn:
            if run_ids is None:
                rows = conn.execute(
                    "SELECT run_id, status FROM ai_runs WHERE client_id = ?",
                    (cid,),
                ).fetchall()
            else:
                clean = [str(rid).strip() for rid in run_ids if str(rid).strip()]
                if not clean:
                    return {"deleted_count": 0, "deleted_ids": [], "skipped_working": []}
                ph = ",".join("?" for _ in clean)
                rows = conn.execute(
                    f"SELECT run_id, status FROM ai_runs WHERE client_id = ? AND run_id IN ({ph})",
                    [cid, *clean],
                ).fetchall()

            for r in rows:
                rid = r["run_id"]
                if r["status"] == "working":
                    skipped_working.append(rid)
                else:
                    deleted_ids.append(rid)

            if deleted_ids:
                ph = ",".join("?" for _ in deleted_ids)
                conn.execute(f"DELETE FROM ai_messages WHERE run_id IN ({ph})", deleted_ids)
                conn.execute(f"DELETE FROM ai_pending_approvals WHERE run_id IN ({ph})", deleted_ids)
                conn.execute(
                    f"DELETE FROM ai_runs WHERE client_id = ? AND run_id IN ({ph})",
                    [cid, *deleted_ids],
                )
                # 仅清理当前用户已无任何消息与运行的空会话
                conn.execute(
                    """
                    DELETE FROM ai_sessions
                    WHERE client_id = ?
                      AND session_id NOT IN (SELECT DISTINCT session_id FROM ai_runs WHERE client_id = ?)
                      AND session_id NOT IN (SELECT DISTINCT session_id FROM ai_messages)
                    """,
                    (cid, cid),
                )
        return {
            "deleted_count": len(deleted_ids),
            "deleted_ids": deleted_ids,
            "skipped_working": skipped_working,
        }

    # =========================================================================
    # C. 高危审批挂起单管理（按 client_id 归属校验）
    # =========================================================================

    def create_pending_approval(
        self,
        session_id: str,
        tool_call_id: str,
        tool_name: str,
        arguments: dict[str, Any],
        target: str,
        impact: str,
        context: dict[str, Any] | None = None,
        run_id: str | None = None,
        client_id: str = "default",
    ) -> dict[str, Any]:
        cid = normalize_client_id(client_id)
        approval_id = f"apr-{uuid.uuid4().hex[:10]}"
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ai_pending_approvals (
                    approval_id, session_id, client_id, run_id, tool_call_id, tool_name,
                    arguments_json, target, impact, context_json, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    approval_id,
                    session_id,
                    cid,
                    run_id,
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
            "client_id": cid,
            "run_id": run_id,
            "tool_call_id": tool_call_id,
            "tool_name": tool_name,
            "arguments": arguments,
            "target": target,
            "impact": impact,
            "context": context or {},
            "status": "pending",
            "created_at": now,
        }

    def get_pending_approval(self, approval_id: str, *, client_id: str | None = None) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            if client_id is not None:
                row = conn.execute(
                    "SELECT * FROM ai_pending_approvals WHERE approval_id = ? AND client_id = ?",
                    (approval_id, normalize_client_id(client_id)),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM ai_pending_approvals WHERE approval_id = ?",
                    (approval_id,),
                ).fetchone()
        if not row:
            return None
        item = dict(row)
        item["arguments"] = _safe_loads(item.pop("arguments_json", None), {})
        item["context"] = _safe_loads(item.pop("context_json", None), {})
        return item

    def list_pending_approvals(self, session_id: str, *, client_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            if client_id is not None:
                rows = conn.execute(
                    "SELECT * FROM ai_pending_approvals WHERE session_id = ? AND client_id = ? AND status = 'pending' ORDER BY created_at ASC",
                    (session_id, normalize_client_id(client_id)),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM ai_pending_approvals WHERE session_id = ? AND status = 'pending' ORDER BY created_at ASC",
                    (session_id,),
                ).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["arguments"] = _safe_loads(item.pop("arguments_json", None), {})
            item["context"] = _safe_loads(item.pop("context_json", None), {})
            out.append(item)
        return out

    def resolve_approval(self, approval_id: str, status: str) -> None:
        now = _utc_now()
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE ai_pending_approvals SET status = ?, resolved_at = ? WHERE approval_id = ?",
                (status, now, approval_id),
            )
