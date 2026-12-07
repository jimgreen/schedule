"""南极秦岭站微电网调度平台 · RTDB 原生读写与外部预测 SQLite 数据源适配器。

默认数据路径统一由根目录 ``config.py`` 中的 ``WORKSPACE`` / ``SCENE`` 解析（均支持入口参数与环境变量覆盖）：
- 电网物理模型来源：{workspace}/{scene}/sqldb/model/devices.db    (SCHEDULE_MODEL_DB)
- 新能源预测来源：  {workspace}/{scene}/sqldb/forecast/renewgen.db (SCHEDULE_RENEWGEN_DB)
- 负荷预测来源：    {workspace}/{scene}/sqldb/forecast/load.db     (SCHEDULE_LOAD_DB)
- 气象预测来源：    {workspace}/{scene}/sqldb/forecast/weather.db  (SCHEDULE_WEATHER_DB)
- 调度计划结果：    {workspace}/{scene}/sqldb/schedule/schedule.db (SCHEDULE_DB_PATH)

RTDB 协议兼容性：
1. 写端：自动在 schedule.db 维护 RTDB 原生元数据目录（rtdb_schema_database / rtdb_schema_tables / rtdb_schema_columns），
   使 RTDB SQLiteDatabase 与 Web 端可直接识别、浏览、按主键查询和编辑调度计划库。
2. 读端：同时兼容读取 RTDB 原生表（storage_format='native'）、RTDB 托管分表（rtdb_data_<name> + c0/c1 列映射）
   与标准 SQLite 预测表（如 forecast_pipeline v7 的 energy_forecasts / weather_forecasts）。
"""

from __future__ import annotations

from hashlib import sha256
import copy
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import threading
import time
from typing import Any, Mapping, Sequence

import config as app_config

DEFAULT_RENEWGEN_DB: Path = app_config.get_renewgen_db_path()
DEFAULT_LOAD_DB: Path = app_config.get_load_db_path()
DEFAULT_WEATHER_DB: Path = app_config.get_weather_db_path()
DEFAULT_MODEL_DB: Path = app_config.get_model_db_path()
DEFAULT_SCHEDULE_DB: Path = app_config.get_schedule_db_path()


def refresh_default_db_paths() -> None:
    """根据 config.py 当前生效的 workspace/scene 同步刷新模块级默认数据库路径。"""
    global DEFAULT_RENEWGEN_DB, DEFAULT_LOAD_DB, DEFAULT_WEATHER_DB, DEFAULT_MODEL_DB, DEFAULT_SCHEDULE_DB
    DEFAULT_RENEWGEN_DB = app_config.get_renewgen_db_path()
    DEFAULT_LOAD_DB = app_config.get_load_db_path()
    DEFAULT_WEATHER_DB = app_config.get_weather_db_path()
    DEFAULT_MODEL_DB = app_config.get_model_db_path()
    DEFAULT_SCHEDULE_DB = app_config.get_schedule_db_path()


app_config.register_config_listener(refresh_default_db_paths)

IDENTIFIER_RE = re.compile(r"^[A-Za-z_\u4e00-\u9fff][A-Za-z0-9_\u4e00-\u9fff]*$")
NUMBER_RE = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$")
TEXT_LITERAL_RE = re.compile(r"^'(?:[^']|'')*'$")

SCHEDULE_TABLE_LABELS: dict[str, str] = {
    "station_meta": "站区基础配置",
    "diesel_generators": "柴油发电机组配置",
    "fuel_curve_points": "柴油机分段油耗曲线",
    "renewables": "风光新能源机组配置",
    "batteries": "构网型电化学储能配置",
    "hydrogen_systems": "制氢储氢燃料电池配置",
    "flexible_loads": "分级柔性可平移负荷配置",
    "grid_connections": "孤岛并网边界配置",
    "security_configs": "孤岛安全校核参数",
    "forecasts": "全站风光荷预测输入",
    "runtime_state": "设备实时运行状态快照",
    "plans": "三层调度计划主表",
    "schedule_dispatch_intervals": "调度计划分步出力明细宽表",
    "control_state": "调度发布执行控制状态",
    "audit_events": "调度审计操作日志",
    "module_modes": "三模块独立计算模式配置",
    "module_runs": "计算模式历史运行记录",
    "module_logs": "计算模式结构化运行日志",
}


def _quote(ident: str) -> str:
    if not IDENTIFIER_RE.match(ident):
        raise ValueError(f"非法标识符: {ident!r}")
    return '"' + ident.replace('"', '""') + '"'


def _finite(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _column_type(declaration: str) -> str:
    decl = (declaration or "").upper()
    if "INT" in decl:
        return "int"
    if any(part in decl for part in ("CHAR", "CLOB", "TEXT")):
        return "str"
    if "BLOB" in decl or not decl:
        return "blob"
    return "double"


def _literal_default(sql: str | None, data_type: str) -> Any:
    if sql is None:
        return None
    if data_type == "str" and TEXT_LITERAL_RE.match(sql):
        return sql[1:-1].replace("''", "'")
    if data_type in {"int", "double"} and re.fullmatch(r"[+-]?\d+", sql):
        val = int(sql)
        if -(2**63) <= val < 2**63:
            return val
    if data_type == "double" and NUMBER_RE.match(sql):
        val = float(sql)
        if math.isfinite(val):
            return val
    return None


# ==================== RTDB 原生目录维护（写端） ====================

def sync_rtdb_native_catalog(
    connection: sqlite3.Connection,
    database_name: str = "schedule",
    database_label: str = "秦岭站微电网调度计划",
    table_labels: Mapping[str, str] | None = None,
) -> None:
    """将 SQLite 物理表结构同步登记到 RTDB 原生元数据目录表。

    完全遵循 D:\\codex\\rtdb\\core\\sqlite_schema.py 的 native 存储格式约定，
    确保 RTDB 引擎与 Web 管理端可直接打开并读写 schedule.db。
    """
    labels = dict(SCHEDULE_TABLE_LABELS)
    if table_labels:
        labels.update(table_labels)

    existing = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='rtdb_schema_database'"
    ).fetchone()
    if existing:
        cols = {row[1] for row in connection.execute("PRAGMA table_info(rtdb_schema_database)")}
        if "storage_format" not in cols:
            connection.execute(
                "ALTER TABLE rtdb_schema_database ADD COLUMN storage_format TEXT NOT NULL DEFAULT 'native'"
            )
    else:
        connection.execute(
            """
            CREATE TABLE rtdb_schema_database (
                version INTEGER PRIMARY KEY CHECK(version=1),
                eng_name TEXT NOT NULL,
                chn_name TEXT NOT NULL,
                storage_format TEXT NOT NULL DEFAULT 'native'
            )
            """
        )
    safe_db_name = database_name if IDENTIFIER_RE.match(database_name) else "schedule"
    connection.execute(
        """
        INSERT INTO rtdb_schema_database(version, eng_name, chn_name, storage_format)
        VALUES (1, ?, ?, 'native')
        ON CONFLICT(version) DO UPDATE SET
            eng_name=excluded.eng_name,
            chn_name=excluded.chn_name,
            storage_format='native'
        """,
        (safe_db_name, database_label),
    )

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS rtdb_schema_tables (
            table_name TEXT PRIMARY KEY,
            chn_name TEXT NOT NULL,
            ordinal INTEGER NOT NULL,
            fingerprint TEXT NOT NULL,
            indexes_json TEXT
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS rtdb_schema_columns (
            table_name TEXT NOT NULL,
            ordinal INTEGER NOT NULL,
            eng_name TEXT NOT NULL,
            chn_name TEXT NOT NULL,
            data_type TEXT NOT NULL,
            primary_key INTEGER NOT NULL CHECK(primary_key IN (0, 1)),
            disp_type TEXT NOT NULL,
            disp_menu TEXT NOT NULL,
            has_default INTEGER NOT NULL CHECK(has_default IN (0, 1)),
            default_json TEXT,
            PRIMARY KEY(table_name, ordinal),
            UNIQUE(table_name, eng_name),
            FOREIGN KEY(table_name) REFERENCES rtdb_schema_tables(table_name) ON DELETE CASCADE
        )
        """
    )

    tables = [
        row[0]
        for row in connection.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type='table'
              AND lower(name) NOT GLOB 'sqlite_*'
              AND lower(name) NOT GLOB 'rtdb_schema_*'
            ORDER BY name
            """
        ).fetchall()
    ]
    stored = {
        row[0]: (int(row[1]), str(row[2]))
        for row in connection.execute(
            "SELECT table_name, ordinal, fingerprint FROM rtdb_schema_tables"
        ).fetchall()
    }

    for removed in set(stored.keys()) - set(tables):
        connection.execute("DELETE FROM rtdb_schema_columns WHERE table_name=?", (removed,))
        connection.execute("DELETE FROM rtdb_schema_tables WHERE table_name=?", (removed,))

    for ordinal, table in enumerate(tables):
        if not IDENTIFIER_RE.match(table):
            continue
        col_defs: list[dict[str, Any]] = []
        for _, col_name, decl, _, default_sql, pk_pos in connection.execute(
            f"PRAGMA table_info({_quote(table)})"
        ).fetchall():
            if not IDENTIFIER_RE.match(col_name):
                continue
            data_type = _column_type(decl)
            col_entry: dict[str, Any] = {
                "eng_name": col_name,
                "chn_name": col_name,
                "data_type": data_type,
                "primary_key": bool(pk_pos),
                "disp_type": data_type,
                "disp_menu": "",
            }
            default_val = _literal_default(default_sql, data_type)
            if default_val is not None:
                col_entry["default_value"] = default_val
            col_defs.append(col_entry)

        if not col_defs or not any(c["primary_key"] for c in col_defs):
            continue

        definition = {
            "head": {"eng_name": table, "chn_name": labels.get(table, table)},
            "columns": col_defs,
        }
        fingerprint = sha256(
            json.dumps(definition, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        old_ordinal, old_fp = stored.get(table, (None, None))
        if old_fp == fingerprint:
            if old_ordinal != ordinal:
                connection.execute(
                    "UPDATE rtdb_schema_tables SET ordinal=? WHERE table_name=?",
                    (ordinal, table),
                )
            continue

        connection.execute(
            """
            INSERT INTO rtdb_schema_tables(table_name, chn_name, ordinal, fingerprint, indexes_json)
            VALUES (?, ?, ?, ?, NULL)
            ON CONFLICT(table_name) DO UPDATE SET
                chn_name=excluded.chn_name,
                ordinal=excluded.ordinal,
                fingerprint=excluded.fingerprint,
                indexes_json=NULL
            """,
            (table, definition["head"]["chn_name"], ordinal, fingerprint),
        )
        connection.execute("DELETE FROM rtdb_schema_columns WHERE table_name=?", (table,))
        connection.executemany(
            """
            INSERT INTO rtdb_schema_columns(
                table_name, ordinal, eng_name, chn_name, data_type,
                primary_key, disp_type, disp_menu, has_default, default_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    table,
                    idx,
                    col["eng_name"],
                    col["chn_name"],
                    col["data_type"],
                    int(col["primary_key"]),
                    col["disp_type"],
                    col["disp_menu"],
                    int("default_value" in col),
                    json.dumps(col["default_value"], ensure_ascii=False)
                    if "default_value" in col
                    else None,
                )
                for idx, col in enumerate(col_defs)
            ],
        )


# ==================== 基于文件指纹的只读查询强一致缓存 ====================

_RTDB_CACHE_LOCK = threading.RLock()
_INSPECT_CACHE: dict[tuple[str, bool], tuple[tuple[Any, ...], dict[str, Any]]] = {}
_SERIES_CACHE: dict[tuple[Any, ...], tuple[tuple[Any, ...], list[dict[str, Any]], dict[str, Any]]] = {}
_MAX_SERIES_CACHE_ITEMS = 128


def _file_stat_sig(path: Path) -> tuple[bool, int, int]:
    try:
        st = path.stat()
        return (True, int(st.st_mtime_ns), int(st.st_size))
    except OSError:
        return (False, 0, 0)


def _db_file_signature(path: Path) -> tuple[Any, ...]:
    """采样 SQLite 主文件及其伴生 -wal 文件的 (exists, mtime_ns, size)，任意写入立即失效缓存。"""
    resolved = path.resolve()
    wal_path = Path(f"{resolved}-wal")
    return (_file_stat_sig(resolved), _file_stat_sig(wal_path))


def invalidate_rtdb_cache(db_path: str | Path | None = None) -> None:
    """手动清理 RTDB 只读缓存（写入后可立即触发）。"""
    with _RTDB_CACHE_LOCK:
        if db_path is None:
            _INSPECT_CACHE.clear()
            _SERIES_CACHE.clear()
            return
        target = str(Path(db_path).resolve())
        for k in [key for key in _INSPECT_CACHE if key[0] == target]:
            _INSPECT_CACHE.pop(k, None)
        for k in [key for key in _SERIES_CACHE if key[0] == target]:
            _SERIES_CACHE.pop(k, None)


# ==================== 通用 RTDB 读写客户端（兼容 native 与 rtdb_data_*） ====================

def _connect_ro(path: Path, timeout: float = 5.0) -> sqlite3.Connection:
    """以只读 URI 方式连接 SQLite（兼容 WAL 并发读写，绝不改动外部库文件）。"""
    resolved = Path(path).resolve()
    uri = f"{resolved.as_uri()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=timeout, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA query_only = ON")
    except sqlite3.Error:
        pass
    return conn


def _detect_storage_format(conn: sqlite3.Connection) -> str:
    has_meta = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='rtdb_schema_database'"
    ).fetchone()
    if not has_meta:
        return "plain_sqlite"
    cols = {r[1] for r in conn.execute("PRAGMA table_info(rtdb_schema_database)").fetchall()}
    if "storage_format" in cols:
        row = conn.execute("SELECT storage_format FROM rtdb_schema_database WHERE version=1").fetchone()
        if row and row[0] == "native":
            return "native"
    # 检查是否存在 rtdb_data_* 托管物理表
    managed = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name GLOB 'rtdb_data_*' LIMIT 1"
    ).fetchone()
    return "rtdb_managed" if managed else "native"


def _resolve_physical_table(
    conn: sqlite3.Connection,
    logical_table: str,
    existing_tables: set[str] | None = None,
) -> tuple[str, list[tuple[str, str]], list[str]]:
    """解析逻辑表对应的物理表名、[(物理列名, 逻辑列名)] 及主键列表。"""
    if not IDENTIFIER_RE.match(logical_table):
        raise ValueError(f"非法表名: {logical_table!r}")

    if existing_tables is None:
        existing_tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }

    # 1. RTDB 托管分表格式：rtdb_data_<table_name> + rtdb_schema_columns (c0, c1, ...)
    managed_name = f"rtdb_data_{logical_table}"
    if managed_name in existing_tables and "rtdb_schema_columns" in existing_tables:
        col_rows = conn.execute(
            """
            SELECT ordinal, eng_name, primary_key
            FROM rtdb_schema_columns
            WHERE table_name=?
            ORDER BY ordinal ASC
            """,
            (logical_table,),
        ).fetchall()
        if col_rows:
            col_map = [(f"c{int(r[0])}", str(r[1])) for r in col_rows]
            pks = [str(r[1]) for r in col_rows if int(r[2]) == 1]
            return managed_name, col_map, pks

    # 2. 原生表格式（RTDB native 或普通 SQLite）
    if logical_table in existing_tables:
        info = conn.execute(f"PRAGMA table_info({_quote(logical_table)})").fetchall()
        col_map = [(str(r[1]), str(r[1])) for r in info]
        pks = [str(r[1]) for r in sorted(info, key=lambda x: x[5]) if int(r[5]) > 0]
        return logical_table, col_map, pks

    raise KeyError(f"未找到表: {logical_table}")


def inspect_rtdb_database(db_path: str | Path, *, include_row_counts: bool = True) -> dict[str, Any]:
    """检查目标 RTDB/SQLite 库的存在性、目录格式与全部逻辑表摘要（带主文件+WAL指纹强一致缓存）。"""
    path = Path(db_path)
    if not path.is_file():
        return {
            "path": str(path),
            "exists": False,
            "storage_format": "missing",
            "database_name": path.stem,
            "database_label": path.stem,
            "tables": [],
        }

    resolved_str = str(path.resolve())
    sig = _db_file_signature(path)
    cache_key = (resolved_str, bool(include_row_counts))
    with _RTDB_CACHE_LOCK:
        cached = _INSPECT_CACHE.get(cache_key)
        if cached is not None and cached[0] == sig:
            return copy.deepcopy(cached[1])
        # 若请求免行数版且已有带行数缓存，直接复用避免二次读盘
        if not include_row_counts:
            cached_full = _INSPECT_CACHE.get((resolved_str, True))
            if cached_full is not None and cached_full[0] == sig:
                return copy.deepcopy(cached_full[1])

    conn = _connect_ro(path)
    try:
        existing_tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        fmt = _detect_storage_format(conn)
        db_name, db_label = path.stem, path.stem
        tables_out: list[dict[str, Any]] = []

        if fmt in {"native", "rtdb_managed"}:
            if "rtdb_schema_database" in existing_tables:
                row = conn.execute("SELECT eng_name, chn_name FROM rtdb_schema_database WHERE version=1").fetchone()
                if row:
                    db_name, db_label = str(row[0]), str(row[1])
            if "rtdb_schema_tables" in existing_tables:
                for t_name, chn_name in conn.execute(
                    "SELECT table_name, chn_name FROM rtdb_schema_tables ORDER BY ordinal, table_name"
                ).fetchall():
                    try:
                        phys, col_map, pks = _resolve_physical_table(conn, str(t_name), existing_tables=existing_tables)
                        cnt = (
                            int(conn.execute(f"SELECT COUNT(*) FROM {_quote(phys)}").fetchone()[0])
                            if include_row_counts
                            else -1
                        )
                        tables_out.append(
                            {
                                "table_name": str(t_name),
                                "chn_name": str(chn_name),
                                "physical_table": phys,
                                "row_count": cnt,
                                "columns": [logical for _, logical in col_map],
                                "primary_keys": pks,
                            }
                        )
                    except (KeyError, sqlite3.Error):
                        continue

        if not tables_out:
            for t_name in sorted(existing_tables):
                low = t_name.lower()
                if low.startswith(("sqlite_", "rtdb_schema_", "rtdb_metadata_")):
                    continue
                logical = t_name[len("rtdb_data_") :] if t_name.startswith("rtdb_data_") else t_name
                try:
                    phys, col_map, pks = _resolve_physical_table(conn, logical, existing_tables=existing_tables)
                    cnt = (
                        int(conn.execute(f"SELECT COUNT(*) FROM {_quote(phys)}").fetchone()[0])
                        if include_row_counts
                        else -1
                    )
                    tables_out.append(
                        {
                            "table_name": logical,
                            "chn_name": SCHEDULE_TABLE_LABELS.get(logical, logical),
                            "physical_table": phys,
                            "row_count": cnt,
                            "columns": [lg for _, lg in col_map],
                            "primary_keys": pks,
                        }
                    )
                except (KeyError, sqlite3.Error):
                    continue

        result = {
            "path": str(path),
            "exists": True,
            "storage_format": fmt,
            "database_name": db_name,
            "database_label": db_label,
            "tables": tables_out,
        }
        with _RTDB_CACHE_LOCK:
            _INSPECT_CACHE[cache_key] = (sig, copy.deepcopy(result))
        return result
    finally:
        conn.close()


def rtdb_read_rows(
    db_path: str | Path,
    table: str,
    *,
    where: Mapping[str, Any] | None = None,
    order_by: str | None = None,
    descending: bool = False,
    limit: int = 500,
) -> list[dict[str, Any]]:
    """从 RTDB（native / rtdb_data_*）或标准 SQLite 库安全只读查询记录。"""
    path = Path(db_path)
    if not path.is_file():
        raise FileNotFoundError(f"数据库不存在: {path}")

    conn = _connect_ro(path)
    try:
        phys, col_map, _ = _resolve_physical_table(conn, table)
        logical_to_phys = {logical: physical for physical, logical in col_map}
        select_expr = ", ".join(f"{_quote(p)} AS {_quote(l)}" for p, l in col_map)

        clauses: list[str] = []
        params: list[Any] = []
        for key, val in (where or {}).items():
            if key not in logical_to_phys:
                raise ValueError(f"表 {table} 不存在字段 {key}")
            clauses.append(f"{_quote(logical_to_phys[key])} = ?")
            params.append(val)

        sql = f"SELECT {select_expr} FROM {_quote(phys)}"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        if order_by:
            if order_by not in logical_to_phys:
                raise ValueError(f"表 {table} 不存在排序字段 {order_by}")
            sql += f" ORDER BY {_quote(logical_to_phys[order_by])} {'DESC' if descending else 'ASC'}"
        sql += " LIMIT ?"
        params.append(max(1, min(int(limit), 5000)))

        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def _is_sqlite_busy_error(exc: BaseException) -> bool:
    """判断异常是否为 SQLite 并发锁冲突（SQLITE_BUSY / database is locked）。"""
    if not isinstance(exc, sqlite3.OperationalError):
        return False
    msg = str(exc).lower()
    return ("locked" in msg) or ("busy" in msg)


def _run_sqlite_write_with_retry(
    fn,
    *,
    max_attempts: int = 6,
    base_delay: float = 0.05,
    max_delay: float = 0.5,
):
    """对 SQLite 写事务执行轻量指数退避重试，缓解跨进程瞬时 SQLITE_BUSY / locked。"""
    delay = base_delay
    for attempt in range(max(1, int(max_attempts))):
        try:
            return fn()
        except sqlite3.OperationalError as exc:
            if not _is_sqlite_busy_error(exc) or attempt + 1 >= max_attempts:
                raise
            time.sleep(min(delay, max_delay))
            delay = min(delay * 2.0, max_delay)


def rtdb_upsert_rows(
    db_path: str | Path,
    table: str,
    rows: Sequence[Mapping[str, Any]],
) -> int:
    """向 RTDB 原生表或托管表按主键原子 Upsert 写入行数据（显式 BEGIN IMMEDIATE + 锁冲突重试）。"""
    if not rows:
        return 0
    path = Path(db_path)
    if not path.is_file():
        raise FileNotFoundError(f"数据库不存在: {path}")

    def _do_upsert() -> int:
        # 使用 isolation_level=None 配合显式 BEGIN IMMEDIATE，避免 DEFERRED 读升写绕过 busy_timeout
        conn = sqlite3.connect(path, timeout=30, check_same_thread=False, isolation_level=None)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA busy_timeout = 30000")
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("BEGIN IMMEDIATE")
            try:
                phys, col_map, pks = _resolve_physical_table(conn, table)
                logical_to_phys = {logical: physical for physical, logical in col_map}
                is_managed = phys.startswith("rtdb_data_")

                written = 0
                for item in rows:
                    valid_cols = [k for k in item.keys() if k in logical_to_phys]
                    if not valid_cols:
                        continue
                    if pks and not all(pk in valid_cols for pk in pks):
                        raise ValueError(f"表 {table} 写入缺少主键字段: {pks}")
                    phys_cols = [_quote(logical_to_phys[k]) for k in valid_cols]
                    placeholders = ", ".join(["?"] * len(valid_cols))
                    values = [item[k] for k in valid_cols]

                    if is_managed and pks:
                        pk_where = " AND ".join(f"{_quote(logical_to_phys[pk])}=?" for pk in pks)
                        pk_vals = [item[pk] for pk in pks]
                        exists = conn.execute(
                            f"SELECT 1 FROM {_quote(phys)} WHERE {pk_where} LIMIT 1", pk_vals
                        ).fetchone()
                        if exists:
                            non_pk = [k for k in valid_cols if k not in pks]
                            if non_pk:
                                set_expr = ", ".join(f"{_quote(logical_to_phys[k])}=?" for k in non_pk)
                                conn.execute(
                                    f"UPDATE {_quote(phys)} SET {set_expr} WHERE {pk_where}",
                                    [item[k] for k in non_pk] + pk_vals,
                                )
                        else:
                            conn.execute(
                                f"INSERT INTO {_quote(phys)} ({', '.join(phys_cols)}) VALUES ({placeholders})",
                                values,
                            )
                    else:
                        conn.execute(
                            f"INSERT OR REPLACE INTO {_quote(phys)} ({', '.join(phys_cols)}) VALUES ({placeholders})",
                            values,
                        )
                    written += 1
                conn.execute("COMMIT")
                return written
            except Exception:
                if conn.in_transaction:
                    try:
                        conn.execute("ROLLBACK")
                    except sqlite3.Error:
                        pass
                raise
        finally:
            conn.close()

    written = _run_sqlite_write_with_retry(_do_upsert)
    invalidate_rtdb_cache(path)
    return written


# ==================== 外部四库（renewgen / load / weather / devices）标准建表 DDL ====================

RENEWGEN_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS renewgen_forecasts (
    run_id TEXT NOT NULL,
    point_id TEXT NOT NULL,
    issued_at_utc TEXT NOT NULL,
    target_time_utc TEXT NOT NULL,
    horizon TEXT NOT NULL,
    pv_power_kw REAL,
    wind_power_kw REAL,
    renewable_power_kw REAL,
    pv_available_power_kw REAL,
    wind_available_power_kw REAL,
    prediction_basis TEXT NOT NULL DEFAULT 'available_power',
    model_name TEXT NOT NULL DEFAULT '',
    quality_score REAL,
    PRIMARY KEY(run_id, target_time_utc)
);
"""

LOAD_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS load_forecasts (
    run_id TEXT NOT NULL,
    point_id TEXT NOT NULL,
    issued_at_utc TEXT NOT NULL,
    target_time_utc TEXT NOT NULL,
    horizon TEXT NOT NULL,
    load_kw REAL,
    model_name TEXT NOT NULL DEFAULT '',
    quality_score REAL,
    PRIMARY KEY(run_id, target_time_utc)
);
"""

WEATHER_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS weather_forecasts (
    run_id TEXT NOT NULL,
    point_id TEXT NOT NULL,
    issued_at_utc TEXT NOT NULL,
    target_time_utc TEXT NOT NULL,
    horizon TEXT NOT NULL,
    wind_speed_mps REAL,
    temperature_c REAL,
    solar_radiation_wm2 REAL,
    source TEXT NOT NULL DEFAULT '',
    model_name TEXT NOT NULL DEFAULT '',
    quality_score REAL,
    PRIMARY KEY(run_id, target_time_utc)
);
"""

DEVICES_MODEL_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS Model (
    path TEXT PRIMARY KEY,
    name TEXT,
    p_base INTEGER,
    u_unit TEXT,
    p_unit TEXT,
    i_unit TEXT
);
CREATE TABLE IF NOT EXISTS ACGenerator (
    idx INTEGER PRIMARY KEY,
    name TEXT,
    dev_type TEXT,
    node INTEGER,
    control_type TEXT,
    p_set REAL,
    p_max REAL,
    p_min REAL,
    q_set REAL,
    q_max REAL,
    q_min REAL,
    v_set REAL,
    alpha REAL,
    run_stat INTEGER,
    rated_capacity REAL,
    rated_voltage REAL,
    v_max REAL,
    v_min REAL
);
CREATE TABLE IF NOT EXISTS DCGenerator (
    idx INTEGER PRIMARY KEY,
    name TEXT,
    dev_type TEXT,
    node INTEGER,
    control_type TEXT,
    v_set REAL,
    p_set REAL,
    p_max REAL,
    p_min REAL,
    i_set REAL,
    run_stat INTEGER,
    rated_capacity REAL,
    rated_voltage REAL,
    v_max REAL,
    v_min REAL
);
CREATE TABLE IF NOT EXISTS ACDieselGen (
    idx INTEGER PRIMARY KEY,
    idx_acgenerator INTEGER,
    diesel_unit_model TEXT,
    fuel_grade TEXT,
    specific_fuel_consumption REAL,
    fuel_tank_capacity REAL,
    rated_speed REAL,
    start_time REAL
);
CREATE TABLE IF NOT EXISTS ACWindGen (
    idx INTEGER PRIMARY KEY,
    idx_acgenerator INTEGER,
    wind_turbine_model TEXT,
    cut_in_wind_speed REAL,
    rated_wind_speed REAL,
    cut_out_wind_speed REAL,
    rotor_diameter REAL,
    hub_height REAL
);
CREATE TABLE IF NOT EXISTS ACPVGen (
    idx INTEGER PRIMARY KEY,
    idx_acgenerator INTEGER,
    pv_module_model TEXT,
    module_efficiency REAL,
    array_area REAL,
    mppt_count INTEGER,
    reference_irradiance REAL,
    reference_temperature REAL,
    temperature_coefficient REAL
);
CREATE TABLE IF NOT EXISTS DCPVGen (
    idx INTEGER PRIMARY KEY,
    idx_dcgenerator INTEGER,
    pv_module_model TEXT,
    module_efficiency REAL,
    array_area REAL,
    mppt_count INTEGER,
    reference_irradiance REAL,
    reference_temperature REAL,
    temperature_coefficient REAL
);
CREATE TABLE IF NOT EXISTS ACStorageGen (
    idx INTEGER PRIMARY KEY,
    idx_acgenerator INTEGER,
    storage_technology TEXT,
    battery_rack_count INTEGER,
    energy_capacity REAL,
    charge_discharge_efficiency REAL,
    max_charge_power REAL,
    max_discharge_power REAL,
    state_of_charge REAL,
    soc_upper_limit REAL,
    soc_lower_limit REAL,
    max_daily_cycles REAL
);
CREATE TABLE IF NOT EXISTS DCStorageGen (
    idx INTEGER PRIMARY KEY,
    idx_dcgenerator INTEGER,
    storage_technology TEXT,
    battery_rack_count INTEGER,
    energy_capacity REAL,
    charge_discharge_efficiency REAL,
    max_charge_power REAL,
    max_discharge_power REAL,
    state_of_charge REAL,
    soc_upper_limit REAL,
    soc_lower_limit REAL,
    max_daily_cycles REAL
);
CREATE TABLE IF NOT EXISTS AcE2Hydro (
    idx INTEGER PRIMARY KEY,
    name TEXT,
    run_stat INTEGER,
    control_type TEXT,
    e2h_coeff REAL,
    idx_ac_load_t1 INTEGER,
    idx_h2_unit_t2 INTEGER
);
CREATE TABLE IF NOT EXISTS Hydro2DcE (
    idx INTEGER PRIMARY KEY,
    name TEXT,
    run_stat INTEGER,
    control_type TEXT,
    h2e_coeff REAL,
    idx_dc_unit_t1 INTEGER,
    idx_h2_load_t2 INTEGER
);
CREATE TABLE IF NOT EXISTS HydroStorage (
    idx INTEGER PRIMARY KEY,
    name TEXT,
    dev_type TEXT,
    node INTEGER,
    control_type TEXT,
    pressure_set REAL,
    flow_set REAL,
    alpha REAL,
    flow_min REAL,
    flow_max REAL,
    run_stat INTEGER
);
CREATE TABLE IF NOT EXISTS ACLoad (
    idx INTEGER PRIMARY KEY,
    name TEXT,
    dev_type TEXT,
    node INTEGER,
    p_set REAL,
    p_max REAL,
    p_min REAL,
    q_max REAL,
    q_min REAL,
    run_stat INTEGER,
    rated_capacity REAL,
    pbase REAL
);
CREATE TABLE IF NOT EXISTS DCLoad (
    idx INTEGER PRIMARY KEY,
    name TEXT,
    dev_type TEXT,
    node INTEGER,
    p_max REAL,
    p_min REAL,
    run_stat INTEGER,
    rated_capacity REAL,
    pbase REAL
);
"""


def _ensure_sqlite_schema(db_path: str | Path, ddl: str, db_name: str, db_label: str) -> None:
    """仅当外部数据库文件不存在或为空文件（0 字节）时按需初始化空表结构与 RTDB 元数据目录。
    对于已存在且非空的外部库，作为只读解析器绝不以读写方式打开、绝不执行 DDL 或改写其元数据。
    """
    path = Path(db_path)
    try:
        if path.is_file() and path.stat().st_size > 0:
            return
    except OSError:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(path, timeout=30, check_same_thread=False)
        conn.row_factory = sqlite3.Row
    except (OSError, sqlite3.Error):
        return
    try:
        conn.execute("PRAGMA busy_timeout = 30000")
        # 双重检查：避免并发进程刚完成初始化后重复建表
        has_any_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' LIMIT 1"
        ).fetchone()
        if has_any_table is not None:
            return
        conn.executescript(ddl)
        sync_rtdb_native_catalog(conn, database_name=db_name, database_label=db_label)
        conn.commit()
    except sqlite3.Error:
        pass
    finally:
        conn.close()


def ensure_renewgen_schema(db_path: str | Path) -> None:
    _ensure_sqlite_schema(db_path, RENEWGEN_SCHEMA_SQL, "renewgen", "新能源功率预测")


def ensure_load_schema(db_path: str | Path) -> None:
    _ensure_sqlite_schema(db_path, LOAD_SCHEMA_SQL, "load", "负荷功率预测")


def ensure_weather_schema(db_path: str | Path) -> None:
    _ensure_sqlite_schema(db_path, WEATHER_SCHEMA_SQL, "weather", "气象预测")


def ensure_model_schema(db_path: str | Path) -> None:
    _ensure_sqlite_schema(db_path, DEVICES_MODEL_SCHEMA_SQL, "devices", "秦岭站电网物理模型")


# ==================== 三预测库（renewgen / load / weather）统一读取器 ====================

def _resample_series(values: list[float], target_steps: int, source_interval_min: int, target_interval_min: int) -> list[float]:
    """将外部预测序列平滑重采样或对齐至调度层级所需的精确步数。"""
    if not values or target_steps <= 0:
        return []

    cleaned = [max(0.0, float(v)) if not math.isnan(float(v)) else 0.0 for v in values]
    if source_interval_min > 0 and target_interval_min > source_interval_min and target_interval_min % source_interval_min == 0:
        ratio = target_interval_min // source_interval_min
        if len(cleaned) >= ratio:
            grouped: list[float] = []
            for i in range(0, len(cleaned), ratio):
                chunk = cleaned[i : i + ratio]
                if chunk:
                    grouped.append(sum(chunk) / len(chunk))
            cleaned = grouped
    elif source_interval_min > 0 and target_interval_min < source_interval_min and source_interval_min % target_interval_min == 0:
        ratio = source_interval_min // target_interval_min
        expanded: list[float] = []
        for idx, val in enumerate(cleaned):
            nxt = cleaned[idx + 1] if idx + 1 < len(cleaned) else val
            for sub in range(ratio):
                alpha = sub / ratio
                expanded.append(val * (1.0 - alpha) + nxt * alpha)
        cleaned = expanded

    if len(cleaned) >= target_steps:
        return [round(v, 3) for v in cleaned[:target_steps]]
    # 若预测尾段略短于目标步数，循环延拓最后周期以保证 MILP 步长严格完整
    out = list(cleaned)
    while len(out) < target_steps:
        out.append(cleaned[len(out) % len(cleaned)])
    return [round(v, 3) for v in out]


def _resample_signed(values: list[float], target_steps: int, source_interval_min: int, target_interval_min: int) -> list[float]:
    """支持负值（如南极极寒气温 °C）的预测序列重采样对齐。"""
    if not values or target_steps <= 0:
        return []
    cleaned = [float(v) for v in values]
    if source_interval_min > 0 and target_interval_min > source_interval_min and target_interval_min % source_interval_min == 0:
        ratio = target_interval_min // source_interval_min
        if len(cleaned) >= ratio:
            cleaned = [sum(cleaned[i : i + ratio]) / len(cleaned[i : i + ratio]) for i in range(0, len(cleaned), ratio)]
    elif source_interval_min > 0 and target_interval_min < source_interval_min and source_interval_min % target_interval_min == 0:
        ratio = source_interval_min // target_interval_min
        expanded: list[float] = []
        for idx, val in enumerate(cleaned):
            nxt = cleaned[idx + 1] if idx + 1 < len(cleaned) else val
            for sub in range(ratio):
                alpha = sub / ratio
                expanded.append(val * (1.0 - alpha) + nxt * alpha)
        cleaned = expanded

    if len(cleaned) >= target_steps:
        return [round(v, 2) for v in cleaned[:target_steps]]
    out = list(cleaned)
    while len(out) < target_steps:
        out.append(cleaned[len(out) % len(cleaned)])
    return [round(v, 2) for v in out]


def _pick_column(columns: Sequence[str], candidates: Sequence[str]) -> str | None:
    lower_map = {c.lower(): c for c in columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    return None


def _horizon_candidates(module: str) -> tuple[str, ...]:
    if module == "weekly":
        return ("week_ahead", "weekly", "day_ahead")
    if module == "daily":
        return ("day_ahead", "daily", "week_ahead")
    return ("ultrashort", "hour_ahead", "intraday", "hourly", "day_ahead")


class ForecastDataSourceReader:
    """面向秦岭站三大预测 RTDB/SQLite 库（renewgen / load / weather）的统一只读适配器。"""

    def __init__(
        self,
        renewgen_db: str | Path | None = None,
        load_db: str | Path | None = None,
        weather_db: str | Path | None = None,
    ) -> None:
        self.renewgen_db = Path(renewgen_db) if renewgen_db is not None else app_config.get_renewgen_db_path()
        self.load_db = Path(load_db) if load_db is not None else app_config.get_load_db_path()
        self.weather_db = Path(weather_db) if weather_db is not None else app_config.get_weather_db_path()
        self.ensure_schemas()

    def ensure_schemas(self) -> None:
        """仅在三大预测数据库文件不存在或为空文件时初始化标准空表结构；已存在非空外部库保持严格只读。"""
        ensure_renewgen_schema(self.renewgen_db)
        ensure_load_schema(self.load_db)
        ensure_weather_schema(self.weather_db)

    def _query_latest_series(
        self,
        db_path: Path,
        preferred_tables: Sequence[str],
        required_any_cols: Sequence[str],
        module: str,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """从指定预测库读取最新一批次（按 issued_at_utc / run_id）的按时间正序记录（带文件指纹强一致缓存）。"""
        if not db_path.is_file():
            return [], {"source": "missing", "path": str(db_path), "available": False}

        resolved_str = str(db_path.resolve())
        sig = _db_file_signature(db_path)
        s_key = (resolved_str, tuple(preferred_tables), tuple(required_any_cols), str(module))
        with _RTDB_CACHE_LOCK:
            cached = _SERIES_CACHE.get(s_key)
            if cached is not None and cached[0] == sig:
                return [dict(r) for r in cached[1]], dict(cached[2])

        info = inspect_rtdb_database(db_path, include_row_counts=False)
        tables_by_name = {t["table_name"].lower(): t for t in info["tables"]}
        chosen_table: dict[str, Any] | None = None

        for pref in preferred_tables:
            t = tables_by_name.get(pref.lower())
            if t and any(_pick_column(t["columns"], [c]) for c in required_any_cols):
                chosen_table = t
                break

        if chosen_table is None:
            for t in info["tables"]:
                if any(_pick_column(t["columns"], [c]) for c in required_any_cols):
                    chosen_table = t
                    break

        if chosen_table is None:
            meta_missing = {
                "source": "no_matching_table",
                "path": str(db_path),
                "storage_format": info["storage_format"],
                "available": False,
            }
            return [], meta_missing

        t_name = chosen_table["table_name"]
        cols = chosen_table["columns"]
        horizon_col = _pick_column(cols, ("horizon", "plan_kind", "tier"))
        run_col = _pick_column(cols, ("run_id", "batch_id"))
        issued_col = _pick_column(cols, ("issued_at_utc", "issued_at", "created_at", "updated_at"))
        time_col = _pick_column(cols, ("target_time_utc", "timestamp_utc", "timestamp", "time", "step"))
        point_col = _pick_column(cols, ("point_id", "station_id", "object_id"))

        # 读取候选 horizon 的最新数据（先用 LIMIT 1 探查存在性，避免对不存在的 horizon 做全表排序扫描）
        rows: list[dict[str, Any]] = []
        matched_horizon: str | None = None

        if horizon_col:
            phys_name = chosen_table.get("physical_table") or t_name
            try:
                conn_probe = _connect_ro(db_path)
                try:
                    phys_tbl, col_map, _ = _resolve_physical_table(conn_probe, t_name)
                    l2p = {lg: ph for ph, lg in col_map}
                    h_phys = l2p.get(horizon_col, horizon_col)
                    for h_cand in _horizon_candidates(module):
                        hit = conn_probe.execute(
                            f"SELECT 1 FROM {_quote(phys_tbl)} WHERE {_quote(h_phys)} = ? LIMIT 1",
                            (h_cand,),
                        ).fetchone()
                        if hit is not None:
                            matched_horizon = h_cand
                            break
                finally:
                    conn_probe.close()
            except sqlite3.Error:
                matched_horizon = None

            if matched_horizon is not None:
                rows = rtdb_read_rows(
                    db_path,
                    t_name,
                    where={horizon_col: matched_horizon},
                    order_by=issued_col or time_col,
                    descending=True,
                    limit=2000,
                )

        if not rows:
            rows = rtdb_read_rows(
                db_path,
                t_name,
                order_by=issued_col or time_col,
                descending=True,
                limit=2000,
            )

        if not rows:
            return [], {
                "source": "empty",
                "path": str(db_path),
                "table": t_name,
                "storage_format": info["storage_format"],
                "available": False,
            }

        # 锁定最新批次（优先 run_id，其次 issued_at_utc）与同一全站/首选点位
        latest_run = rows[0].get(run_col) if run_col else None
        latest_issued = rows[0].get(issued_col) if issued_col else None
        if run_col and latest_run is not None:
            rows = [r for r in rows if r.get(run_col) == latest_run]
        elif issued_col and latest_issued is not None:
            rows = [r for r in rows if r.get(issued_col) == latest_issued]

        if point_col:
            # 优先选取全网聚合点位（P001/P003/P008 或包含 grid/all），否则取首行点位
            distinct_pts = list(dict.fromkeys(r.get(point_col) for r in rows if r.get(point_col) is not None))
            if len(distinct_pts) > 1:
                preferred_pt = next(
                    (p for p in distinct_pts if str(p) in {"P001", "P003", "P008", "GRID", "ALL", "station"}),
                    distinct_pts[0],
                )
                rows = [r for r in rows if r.get(point_col) == preferred_pt]

        if time_col:
            rows.sort(key=lambda r: str(r.get(time_col, "")))

        # 自动推断源序列采样间隔（分钟）
        source_interval = 15
        if time_col and len(rows) >= 2:
            try:
                from datetime import datetime

                t0 = datetime.fromisoformat(str(rows[0][time_col]).replace("Z", "+00:00"))
                t1 = datetime.fromisoformat(str(rows[1][time_col]).replace("Z", "+00:00"))
                diff_m = int(round(abs((t1 - t0).total_seconds()) / 60.0))
                if diff_m in {5, 10, 15, 30, 60}:
                    source_interval = diff_m
            except Exception:
                source_interval = 60 if (module == "weekly" and len(rows) <= 200) else 15

        meta = {
            "source": "rtdb_sqlite",
            "path": str(db_path),
            "table": t_name,
            "storage_format": info["storage_format"],
            "horizon": matched_horizon,
            "run_id": latest_run,
            "issued_at": latest_issued,
            "raw_rows": len(rows),
            "source_interval_minutes": source_interval,
            "available": True,
        }
        with _RTDB_CACHE_LOCK:
            if len(_SERIES_CACHE) >= _MAX_SERIES_CACHE_ITEMS:
                _SERIES_CACHE.pop(next(iter(_SERIES_CACHE)), None)
            _SERIES_CACHE[s_key] = (sig, [dict(r) for r in rows], dict(meta))
        return rows, meta

    def load_renewgen(self, module: str, steps: int, interval_minutes: int) -> tuple[dict[str, list[float]] | None, dict[str, Any]]:
        """从 renewgen.db 读取风电与光伏可用出力预测。"""
        rows, meta = self._query_latest_series(
            self.renewgen_db,
            preferred_tables=("energy_forecasts", "renewgen_forecasts", "renewable_forecasts", "power_forecasts"),
            required_any_cols=("wind_available_power_kw", "wind_power_kw", "wind_kw", "pv_available_power_kw", "pv_power_kw", "pv_kw"),
            module=module,
        )
        if not rows:
            return None, meta

        cols = list(rows[0].keys())
        wind_col = _pick_column(cols, ("wind_available_power_kw", "wind_power_kw", "wind_kw", "wind"))
        pv_col = _pick_column(cols, ("pv_available_power_kw", "pv_power_kw", "pv_kw", "solar_power_kw", "pv"))
        src_iv = int(meta.get("source_interval_minutes", 15))

        out: dict[str, list[float]] = {}
        if wind_col:
            raw_w = [_finite(r.get(wind_col)) or 0.0 for r in rows]
            out["wind_kw"] = _resample_series(raw_w, steps, src_iv, interval_minutes)
        if pv_col:
            raw_p = [_finite(r.get(pv_col)) or 0.0 for r in rows]
            out["pv_kw"] = _resample_series(raw_p, steps, src_iv, interval_minutes)
        return (out if out else None), meta

    def load_load(self, module: str, steps: int, interval_minutes: int) -> tuple[list[float] | None, dict[str, Any]]:
        """从 load.db 读取负荷预测曲线。"""
        rows, meta = self._query_latest_series(
            self.load_db,
            preferred_tables=("energy_forecasts", "load_forecasts", "demand_forecasts"),
            required_any_cols=("load_kw", "demand_kw", "load_power_kw", "total_load_kw", "load"),
            module=module,
        )
        if not rows:
            return None, meta

        cols = list(rows[0].keys())
        load_col = _pick_column(cols, ("load_kw", "demand_kw", "load_power_kw", "total_load_kw", "load"))
        if not load_col:
            return None, {**meta, "available": False}
        src_iv = int(meta.get("source_interval_minutes", 15))
        raw_d = [_finite(r.get(load_col)) or 0.0 for r in rows]
        return _resample_series(raw_d, steps, src_iv, interval_minutes), meta

    def load_weather(
        self,
        module: str,
        steps: int,
        interval_minutes: int,
    ) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        """严格从 weather.db 读取极地气象预测（风速/辐照/气温）；无库或无数据时返回 None，绝不伪造内存数据。"""
        rows, meta = self._query_latest_series(
            self.weather_db,
            preferred_tables=("weather_forecasts", "nwp_forecasts", "meteo_forecasts", "weather_observations"),
            required_any_cols=("wind_speed_mps", "wind_speed_ms", "wind_speed", "temperature_c", "solar_radiation_wm2", "irradiance_wm2"),
            module=module,
        )
        if not rows:
            return None, meta

        cols = list(rows[0].keys())
        ws_col = _pick_column(cols, ("wind_speed_mps", "wind_speed_ms", "wind_speed_10m", "wind_speed"))
        irr_col = _pick_column(cols, ("solar_radiation_wm2", "irradiance_wm2", "shortwave_radiation", "ghi"))
        t_col = _pick_column(cols, ("temperature_c", "temperature_2m", "temp_c", "temperature"))
        src_iv = int(meta.get("source_interval_minutes", 15))

        ws = (
            _resample_series([_finite(r.get(ws_col)) or 0.0 for r in rows], steps, src_iv, interval_minutes)
            if ws_col
            else None
        )
        irr = (
            _resample_series([_finite(r.get(irr_col)) or 0.0 for r in rows], steps, src_iv, interval_minutes)
            if irr_col
            else None
        )
        temp = (
            _resample_signed([_finite(r.get(t_col)) or 0.0 for r in rows], steps, src_iv, interval_minutes)
            if t_col
            else None
        )

        regimes: list[str] = []
        for idx in range(steps):
            t_val = temp[idx] if temp is not None else None
            w_val = ws[idx] if ws is not None else None
            i_val = irr[idx] if irr is not None else None
            if (t_val is not None and t_val <= -15.5) or (
                w_val is not None and i_val is not None and w_val <= 4.5 and i_val <= 180.0
            ):
                regimes.append("blizzard")
            elif w_val is not None and w_val >= 11.4:
                regimes.append("katabatic_wind")
            else:
                regimes.append("polar_day")

        windows: list[dict[str, Any]] = []
        cur_kind: str | None = None
        cur_start = 0
        for idx, reg in enumerate(regimes):
            if reg in ("blizzard", "katabatic_wind"):
                if cur_kind != reg:
                    if cur_kind is not None:
                        windows.append({"kind": cur_kind, "start_idx": cur_start, "end_idx": idx - 1})
                    cur_kind = reg
                    cur_start = idx
            elif cur_kind is not None:
                windows.append({"kind": cur_kind, "start_idx": cur_start, "end_idx": idx - 1})
                cur_kind = None
        if cur_kind is not None:
            windows.append({"kind": cur_kind, "start_idx": cur_start, "end_idx": len(regimes) - 1})

        return {
            "steps": steps,
            "interval_minutes": interval_minutes,
            "wind_speed_ms": ws,
            "irradiance_wm2": irr,
            "temperature_c": temp,
            "regimes": regimes,
            "windows": windows,
            "source": "rtdb_sqlite",
            "issued_at": meta.get("issued_at"),
            "run_id": meta.get("run_id"),
            "table": meta.get("table"),
        }, meta

    def status_summary(
        self,
        schedule_db: str | Path | None = None,
        model_db: str | Path | None = None,
        *,
        include_row_counts: bool = True,
    ) -> dict[str, Any]:
        """汇总全部 5 个核心 RTDB/SQLite 数据源连接状态与目录元数据。"""
        sched_path = Path(schedule_db) if schedule_db is not None else app_config.get_schedule_db_path()
        mdl_path = Path(model_db) if model_db is not None else app_config.get_model_db_path()
        return {
            "model": inspect_rtdb_database(mdl_path, include_row_counts=include_row_counts),
            "renewgen": inspect_rtdb_database(self.renewgen_db, include_row_counts=include_row_counts),
            "load": inspect_rtdb_database(self.load_db, include_row_counts=include_row_counts),
            "weather": inspect_rtdb_database(self.weather_db, include_row_counts=include_row_counts),
            "schedule": inspect_rtdb_database(sched_path, include_row_counts=include_row_counts),
        }


# ==================== 秦岭站真实电网模型库（devices.db）读取器 ====================

def _norm_ratio(val: Any, default: float, lo: float = 0.0, hi: float = 1.0) -> float:
    """将数据库中的比例/百分比字段（兼容 0~1 与 0~100）规范化至 [lo, hi]。"""
    num = _finite(val)
    if num is None or num <= 0:
        return default
    if num > 1.0:
        num = num / 100.0
    return max(lo, min(hi, num))


class GridModelReader:
    """从秦岭站 RTDB 电网模型库（devices.db）只读解析完整微电网物理台账并构造 CaseData。"""

    def __init__(self, model_db: str | Path | None = None) -> None:
        self.model_db = Path(model_db) if model_db is not None else app_config.get_model_db_path()
        self.ensure_schema()

    def ensure_schema(self) -> None:
        """仅在电网模型库文件不存在或为空文件时初始化标准空表结构；已存在非空外部库保持严格只读。"""
        ensure_model_schema(self.model_db)

    def _safe_rows(self, table: str) -> list[dict[str, Any]]:
        try:
            return rtdb_read_rows(self.model_db, table, limit=1000)
        except (FileNotFoundError, KeyError, ValueError, sqlite3.Error) as exc:
            from .runtime_log import get_runtime_logger
            rlog = get_runtime_logger()
            if rlog is not None:
                rlog.log_throttled(f"rtdb_safe_rows:{self.model_db.name}:{table}", "WARNING", "rtdb", "device_table_read_failed", f"读取模型库设备表 {table} 失败，已降级为空", cooldown_sec=60.0, exc=exc)
            return []

    def load_case_from_devices_db(
        self,
        existing_forecast: dict[str, list[float]] | None = None,
    ) -> tuple[Any | None, dict[str, Any]]:
        """解析 devices.db 中的风/光/柴/储/氢/负荷物理设备，返回 (CaseData, 元数据摘要)。"""
        from .schemas import (
            Battery,
            CaseData,
            DieselGenerator,
            Electrolyzer,
            FlexibleLoad,
            Forecast,
            FuelCell,
            FuelCurvePoint,
            GridConnection,
            GridSecurityConfig,
            HydrogenSystem,
            HydrogenTank,
            Renewable,
        )

        if not self.model_db.is_file():
            return None, {"available": False, "source": "missing", "path": str(self.model_db)}

        model_rows = self._safe_rows("Model")
        ac_gens = self._safe_rows("ACGenerator")
        dc_gens = self._safe_rows("DCGenerator")
        ac_diesels = {int(r["idx_acgenerator"]): r for r in self._safe_rows("ACDieselGen") if _finite(r.get("idx_acgenerator")) is not None}
        ac_winds = {int(r["idx_acgenerator"]): r for r in self._safe_rows("ACWindGen") if _finite(r.get("idx_acgenerator")) is not None}
        ac_pvs = {int(r["idx_acgenerator"]): r for r in self._safe_rows("ACPVGen") if _finite(r.get("idx_acgenerator")) is not None}
        dc_pvs = {int(r["idx_dcgenerator"]): r for r in self._safe_rows("DCPVGen") if _finite(r.get("idx_dcgenerator")) is not None}
        ac_bats = {int(r["idx_acgenerator"]): r for r in self._safe_rows("ACStorageGen") if _finite(r.get("idx_acgenerator")) is not None}
        dc_bats = {int(r["idx_dcgenerator"]): r for r in self._safe_rows("DCStorageGen") if _finite(r.get("idx_dcgenerator")) is not None}
        e2h_rows = self._safe_rows("AcE2Hydro")
        h2e_rows = self._safe_rows("Hydro2DcE")
        h_tank_rows = self._safe_rows("HydroStorage")
        ac_loads = self._safe_rows("ACLoad")
        dc_loads = self._safe_rows("DCLoad")

        if not (ac_gens or dc_gens):
            return None, {"available": False, "source": "empty", "path": str(self.model_db)}

        default_tag = app_config.get_scene()
        station_tag = str(model_rows[0].get("name") or default_tag) if model_rows else default_tag
        station_name = f"南极秦岭站微电网 ({station_tag})"

        # 1. 柴油发电机组（真实台账 + 由 specific_fuel_consumption 生成分段线性油耗曲线）
        generators: list[DieselGenerator] = []
        for g in ac_gens:
            idx = int(g.get("idx", 0))
            dev_type = str(g.get("dev_type") or "")
            if dev_type != "ac-diesel-source" and idx not in ac_diesels:
                continue
            ext = ac_diesels.get(idx, {})
            p_max = max(10.0, _finite(g.get("p_max")) or _finite(g.get("rated_capacity")) or 300.0)
            p_min_raw = _finite(g.get("p_min"))
            p_min = max(1.0, min(p_max * 0.6, p_min_raw if (p_min_raw is not None and p_min_raw > 0) else p_max * 0.25))
            # 比油耗 g/kWh 折算为 L/kWh（0# 柴油密度约 840 g/L）
            sfc_g = _finite(ext.get("specific_fuel_consumption")) or 210.0
            base_l_per_kwh = max(0.18, min(0.45, sfc_g / 840.0))
            pts = [
                round(p_min, 2),
                round(p_min + (p_max - p_min) * 0.35, 2),
                round(p_min + (p_max - p_min) * 0.70, 2),
                round(p_max, 2),
            ]
            # 低载比油耗略高，额定区比油耗最优且保证分段递增凸性
            lph_factors = (1.18, 1.05, 1.00, 1.02)
            curve = [
                FuelCurvePoint(power_kw=pw, liters_per_hour=round(pw * base_l_per_kwh * fac, 2))
                for pw, fac in zip(pts, lph_factors)
            ]
            ctrl_type = str(g.get("control_type") or "").upper()
            generators.append(
                DieselGenerator(
                    id=f"dg{idx}",
                    name=str(g.get("name") or f"柴油发电机-{idx}"),
                    min_power_kw=round(p_min, 2),
                    max_power_kw=round(p_max, 2),
                    ramp_up_kw_per_step=round(p_max * 0.85, 2),
                    ramp_down_kw_per_step=round(p_max * 0.85, 2),
                    ramp_up_kw_per_hour=round(p_max, 2),
                    ramp_down_kw_per_hour=round(p_max, 2),
                    min_up_steps=2,
                    min_down_steps=2,
                    min_up_minutes=60,
                    min_down_minutes=60,
                    startup_cost=45.0,
                    shutdown_cost=12.0,
                    fuel_price_per_liter=14.5,
                    grid_forming=ctrl_type in {"PH", "VF", "V", "VSG"} or True,
                    initial_on=False,
                    initial_power_kw=0.0,
                    initial_down_steps=4,
                    fuel_curve=curve,
                )
            )

        # 2. 风电与光伏新能源汇总（保留总装机容量以与预测库 wind_kw/pv_kw 精确对应）
        wind_total_kw = 0.0
        wind_count = 0
        pv_total_kw = 0.0
        pv_count = 0

        for g in ac_gens:
            idx = int(g.get("idx", 0))
            dev_type = str(g.get("dev_type") or "")
            cap = max(_finite(g.get("p_max")) or 0.0, _finite(g.get("rated_capacity")) or 0.0)
            if dev_type == "ac-wind-source" or idx in ac_winds:
                wind_total_kw += cap
                wind_count += 1
            elif dev_type == "ac-pv-source" or idx in ac_pvs:
                pv_total_kw += cap
                pv_count += 1

        for g in dc_gens:
            idx = int(g.get("idx", 0))
            dev_type = str(g.get("dev_type") or "")
            cap = max(_finite(g.get("p_max")) or 0.0, _finite(g.get("rated_capacity")) or 0.0)
            if dev_type == "dc-pv-source" or idx in dc_pvs:
                pv_total_kw += cap
                pv_count += 1

        renewables: list[Renewable] = []
        if wind_total_kw > 0:
            renewables.append(
                Renewable(
                    id="wind",
                    name=f"秦岭站风电阵列 ({wind_count}台)",
                    kind="wind",
                    capacity_kw=round(wind_total_kw, 2),
                    curtailment_cost_per_kwh=0.75,
                    forecast_uncertainty_fraction=0.14,
                )
            )
        if pv_total_kw > 0:
            renewables.append(
                Renewable(
                    id="pv",
                    name=f"秦岭站交直流光伏阵列 ({pv_count}组)",
                    kind="pv",
                    capacity_kw=round(pv_total_kw, 2),
                    curtailment_cost_per_kwh=0.70,
                    forecast_uncertainty_fraction=0.10,
                )
            )

        # 3. 交直流电化学储能（完整保留真实台账）
        batteries: list[Battery] = []
        for g in ac_gens:
            idx = int(g.get("idx", 0))
            if str(g.get("dev_type") or "") != "ac-storage" and idx not in ac_bats:
                continue
            ext = ac_bats.get(idx, {})
            cap_kwh = max(10.0, _finite(ext.get("energy_capacity")) or _finite(g.get("rated_capacity")) or 100.0)
            p_chg = max(5.0, _finite(ext.get("max_charge_power")) or _finite(g.get("p_max")) or 50.0)
            p_dis = max(5.0, _finite(ext.get("max_discharge_power")) or _finite(g.get("p_max")) or 50.0)
            eff = _norm_ratio(ext.get("charge_discharge_efficiency"), 0.92, 0.5, 0.99)
            soc_min = _norm_ratio(ext.get("soc_lower_limit"), 0.15, 0.05, 0.45)
            soc_max = _norm_ratio(ext.get("soc_upper_limit"), 0.90, soc_min + 0.2, 0.98)
            soc_init = max(soc_min + 0.05, min(soc_max - 0.05, _norm_ratio(ext.get("state_of_charge"), 0.50, 0.1, 0.95)))
            ctrl_type = str(g.get("control_type") or "").upper()
            batteries.append(
                Battery(
                    id=f"ac_bat{idx}",
                    name=str(g.get("name") or f"交流电化学储能-{idx}"),
                    capacity_kwh=round(cap_kwh, 2),
                    max_charge_kw=round(p_chg, 2),
                    max_discharge_kw=round(p_dis, 2),
                    charge_efficiency=round(eff, 3),
                    discharge_efficiency=round(eff, 3),
                    min_soc=round(soc_min, 3),
                    max_soc=round(soc_max, 3),
                    initial_soc=round(soc_init, 3),
                    terminal_soc=round(soc_init, 3),
                    degradation_cost_per_kwh=0.04,
                    grid_forming=ctrl_type in {"PH", "VF", "V", "VSG"},
                    reserve_duration_hours=0.5,
                    max_daily_cycles=max(0.5, min(20.0, _finite(ext.get("max_daily_cycles")) or 2.0)),
                )
            )

        for g in dc_gens:
            idx = int(g.get("idx", 0))
            if str(g.get("dev_type") or "") != "dc-storage" and idx not in dc_bats:
                continue
            ext = dc_bats.get(idx, {})
            cap_kwh = max(10.0, _finite(ext.get("energy_capacity")) or _finite(g.get("rated_capacity")) or 60.0)
            p_chg = max(5.0, _finite(ext.get("max_charge_power")) or _finite(g.get("rated_capacity")) or 60.0)
            p_dis = max(5.0, _finite(ext.get("max_discharge_power")) or _finite(g.get("rated_capacity")) or 60.0)
            eff = _norm_ratio(ext.get("charge_discharge_efficiency"), 0.95, 0.5, 0.99)
            soc_min = _norm_ratio(ext.get("soc_lower_limit"), 0.20, 0.05, 0.45)
            soc_max = _norm_ratio(ext.get("soc_upper_limit"), 0.90, soc_min + 0.2, 0.98)
            soc_init = max(soc_min + 0.05, min(soc_max - 0.05, _norm_ratio(ext.get("state_of_charge"), 0.50, 0.1, 0.95)))
            ctrl_type = str(g.get("control_type") or "").upper()
            batteries.append(
                Battery(
                    id=f"dc_bat{idx}",
                    name=str(g.get("name") or f"直流电化学储能-{idx}"),
                    capacity_kwh=round(cap_kwh, 2),
                    max_charge_kw=round(p_chg, 2),
                    max_discharge_kw=round(p_dis, 2),
                    charge_efficiency=round(eff, 3),
                    discharge_efficiency=round(eff, 3),
                    min_soc=round(soc_min, 3),
                    max_soc=round(soc_max, 3),
                    initial_soc=round(soc_init, 3),
                    terminal_soc=round(soc_init, 3),
                    degradation_cost_per_kwh=0.04,
                    grid_forming=ctrl_type in {"PH", "VF", "V", "VSG"},
                    reserve_duration_hours=0.5,
                    max_daily_cycles=max(0.5, min(20.0, _finite(ext.get("max_daily_cycles")) or 2.0)),
                )
            )

        # 4. 氢能系统（AcE2Hydro + HydroStorage + Hydro2DcE）
        hydrogen_systems: list[HydrogenSystem] = []
        if e2h_rows or h2e_rows or h_tank_rows:
            e2h = e2h_rows[0] if e2h_rows else {}
            h2e = h2e_rows[0] if h2e_rows else {}
            tank = h_tank_rows[0] if h_tank_rows else {}
            # devices.db 单位换算：flow_max(kg/h或标方) 与 pressure_set(MPa) 折算为标准物理容量
            flow_max = max(1.0, abs(_finite(tank.get("flow_max")) or 2.0))
            pressure_set = max(5.0, _finite(tank.get("pressure_set")) or 29.8)
            tank_cap_kg = round(max(40.0, pressure_set * 4.0), 1)
            ely_max_kw = round(max(30.0, flow_max * 52.0), 1)
            fc_max_kw = round(max(20.0, flow_max * 40.0), 1)
            hydrogen_systems.append(
                HydrogenSystem(
                    id="h2_sys1",
                    name=f"{e2h.get('name', '交流电制氢-1')} / {tank.get('name', '集装格式储氢罐-1')} / {h2e.get('name', '直流燃料电池-1')}",
                    electrolyzer=Electrolyzer(
                        id="ely1",
                        name=str(e2h.get("name") or "交流电制氢-1"),
                        min_power_kw=round(min(15.0, ely_max_kw * 0.15), 2),
                        max_power_kw=ely_max_kw,
                        kwh_per_kg_h2=52.0,
                        efficiency=0.641,
                        min_up_hours=1.0,
                        ramp_up_kw_per_hour=round(ely_max_kw * 2.0, 1),
                        ramp_down_kw_per_hour=round(ely_max_kw * 2.0, 1),
                        startup_cost=3.0,
                        om_cost_per_kwh=0.015,
                        initial_on=False,
                        initial_power_kw=0.0,
                    ),
                    tank=HydrogenTank(
                        id="tank1",
                        name=str(tank.get("name") or "集装格式储氢罐-1"),
                        capacity_kg=tank_cap_kg,
                        min_level_fraction=0.12,
                        max_level_fraction=0.95,
                        initial_level_fraction=0.45,
                        terminal_level_fraction=0.42,
                        self_discharge_per_hour=0.0,
                    ),
                    fuel_cell=FuelCell(
                        id="fc1",
                        name=str(h2e.get("name") or "直流燃料电池-1"),
                        min_power_kw=round(min(10.0, fc_max_kw * 0.15), 2),
                        max_power_kw=fc_max_kw,
                        kg_h2_per_kwh=0.060,
                        efficiency=0.50,
                        min_up_hours=1.0,
                        ramp_up_kw_per_hour=round(fc_max_kw * 2.0, 1),
                        ramp_down_kw_per_hour=round(fc_max_kw * 2.0, 1),
                        startup_cost=4.0,
                        om_cost_per_kwh=0.025,
                        grid_forming=False,
                        initial_on=False,
                        initial_power_kw=0.0,
                    ),
                    allow_simultaneous_operation=False,
                )
            )

        # 5. 交直流负荷基线（从 ACLoad / DCLoad 实际额定值提取）
        base_load_kw = 0.0
        for ld in ac_loads:
            if str(ld.get("dev_type") or "") == "ac-electrolyzer":
                continue
            base_load_kw += _finite(ld.get("pbase")) or _finite(ld.get("p_set")) or _finite(ld.get("rated_capacity")) or 0.0
        for ld in dc_loads:
            base_load_kw += _finite(ld.get("pbase")) or _finite(ld.get("p_set")) or _finite(ld.get("rated_capacity")) or 0.0
        base_load_kw = round(max(10.0, base_load_kw), 2)

        flexible_loads = [
            FlexibleLoad(
                id="flex_heat",
                name="站区柔性电采暖负荷",
                category="thermal_flexible",
                priority="flexible",
                min_kw=round(base_load_kw * 0.08, 1),
                max_kw=round(base_load_kw * 0.30, 1),
                nominal_kw=round(base_load_kw * 0.18, 1),
                shiftable_energy_kwh=round(base_load_kw * 0.18 * 24.0, 1),
                energy_tolerance_fraction=0.10,
                adjustment_cost_per_kwh=0.03,
            )
        ]

        # 预测序列：优先沿用外部预测库传入序列，否则以设备基荷（168点平直基线，不含伪造波动）占位待预测库同步
        if existing_forecast and len(existing_forecast.get("demand_kw", [])) == 168:
            fc = Forecast(
                demand_kw=list(existing_forecast["demand_kw"]),
                wind_kw=list(existing_forecast.get("wind_kw", [0.0] * 168)),
                pv_kw=list(existing_forecast.get("pv_kw", [0.0] * 168)),
                reserve_fraction=0.10,
            )
        else:
            fc = Forecast(
                demand_kw=[base_load_kw] * 168,
                wind_kw=[0.0] * 168,
                pv_kw=[0.0] * 168,
                reserve_fraction=0.10,
            )

        case = CaseData(
            station_name=station_name,
            generators=generators,
            renewables=renewables,
            batteries=batteries,
            hydrogen_systems=hydrogen_systems,
            flexible_loads=flexible_loads,
            grid=GridConnection(
                islanded=True,
                import_limit_kw=0.0,
                export_limit_kw=0.0,
                import_price_per_kwh=0.0,
                export_price_per_kwh=0.0,
            ),
            security=GridSecurityConfig(
                load_reserve_fraction=0.10,
                wind_reserve_fraction=0.14,
                pv_reserve_fraction=0.10,
                min_grid_forming_ratio=0.35,
                min_grid_forming_kw=80.0,
                max_renewable_penetration=1.0,
                max_lost_load_fraction=0.25,
                renewable_curtailment_penalty=0.70,
                lost_load_penalty=20000.0,
                diesel_carbon_kg_per_liter=2.68,
                baseline_diesel_l_per_kwh=0.28,
            ),
            forecast=fc,
            fuel_price_per_liter=14.5,
        )

        meta = {
            "available": True,
            "source": "rtdb_model",
            "path": str(self.model_db),
            "station_name": station_name,
            "counts": {
                "diesel_units": len(generators),
                "wind_units": wind_count,
                "wind_capacity_kw": round(wind_total_kw, 2),
                "pv_units": pv_count,
                "pv_capacity_kw": round(pv_total_kw, 2),
                "batteries": len(batteries),
                "battery_capacity_kwh": round(sum(b.capacity_kwh for b in batteries), 2),
                "hydrogen_systems": len(hydrogen_systems),
                "base_load_kw": base_load_kw,
            },
        }
        return case, meta
