from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys

from fastapi.testclient import TestClient

import api.routes as routes_mod
from api.main import app
from common.rtdb_adapter import (
    DEFAULT_LOAD_DB,
    DEFAULT_MODEL_DB,
    DEFAULT_RENEWGEN_DB,
    DEFAULT_SCHEDULE_DB,
    DEFAULT_WEATHER_DB,
    ForecastDataSourceReader,
    GridModelReader,
    inspect_rtdb_database,
    rtdb_read_rows,
    rtdb_upsert_rows,
)
from common.sample_data import default_case
from common.store import ScheduleStore
from hourly_plan.planner import HourlyPlanner


def _seed_renewgen_native_db(path: Path) -> None:
    """构造标准原生 SQLite 结构的 renewgen.db（包含 week_ahead / day_ahead / ultrashort）。"""
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE energy_forecasts (
            run_id TEXT NOT NULL,
            point_id TEXT NOT NULL,
            issued_at_utc TEXT NOT NULL,
            target_time_utc TEXT NOT NULL,
            horizon TEXT NOT NULL,
            pv_power_kw REAL,
            wind_power_kw REAL,
            pv_available_power_kw REAL,
            wind_available_power_kw REAL,
            PRIMARY KEY(run_id, target_time_utc)
        )
        """
    )
    t0 = datetime(2026, 11, 28, 0, 0, tzinfo=timezone.utc)
    rows = []
    # week_ahead: 168*4 = 672 条 15min 记录 -> 自动重采样聚合为 168×60m
    for i in range(672):
        ts = (t0 + timedelta(minutes=15 * i)).isoformat()
        rows.append(("RUN-W", "P001", "2026-11-28T00:00:00Z", ts, "week_ahead", 80.0, 160.0, 88.0, 176.0))
    # day_ahead: 96 条 15min 记录
    for i in range(96):
        ts = (t0 + timedelta(minutes=15 * i)).isoformat()
        rows.append(("RUN-D", "P001", "2026-11-28T00:00:00Z", ts, "day_ahead", 95.0, 190.0, 102.0, 204.0))
    # ultrashort: 16 条 15min 记录
    for i in range(16):
        ts = (t0 + timedelta(minutes=15 * i)).isoformat()
        rows.append(("RUN-U", "P001", "2026-11-28T00:00:00Z", ts, "ultrashort", 64.0, 148.0, 70.0, 155.0))
    conn.executemany(
        "INSERT INTO energy_forecasts VALUES (?,?,?,?,?,?,?,?,?)", rows
    )
    conn.commit()
    conn.close()


def _seed_load_rtdb_managed_db(path: Path) -> None:
    """构造 RTDB 托管分表格式（rtdb_data_load_forecasts + c0/c1 列映射）的 load.db。"""
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE rtdb_schema_database (
            version INTEGER PRIMARY KEY CHECK(version=1),
            eng_name TEXT NOT NULL,
            chn_name TEXT NOT NULL
        );
        INSERT INTO rtdb_schema_database VALUES (1, 'load', '秦岭负荷预测');
        CREATE TABLE rtdb_schema_tables (
            table_name TEXT PRIMARY KEY,
            chn_name TEXT NOT NULL,
            ordinal INTEGER NOT NULL,
            fingerprint TEXT NOT NULL,
            indexes_json TEXT
        );
        INSERT INTO rtdb_schema_tables VALUES ('load_forecasts', '负荷预测', 0, 'fp-load', NULL);
        CREATE TABLE rtdb_schema_columns (
            table_name TEXT NOT NULL,
            ordinal INTEGER NOT NULL,
            eng_name TEXT NOT NULL,
            chn_name TEXT NOT NULL,
            data_type TEXT NOT NULL,
            primary_key INTEGER NOT NULL,
            disp_type TEXT NOT NULL,
            disp_menu TEXT NOT NULL,
            has_default INTEGER NOT NULL,
            default_json TEXT,
            PRIMARY KEY(table_name, ordinal)
        );
        INSERT INTO rtdb_schema_columns VALUES
            ('load_forecasts', 0, 'run_id', '批次', 'str', 1, 'str', '', 0, NULL),
            ('load_forecasts', 1, 'target_time_utc', '时间', 'str', 1, 'str', '', 0, NULL),
            ('load_forecasts', 2, 'horizon', '尺度', 'str', 0, 'str', '', 0, NULL),
            ('load_forecasts', 3, 'issued_at_utc', '发布时间', 'str', 0, 'str', '', 0, NULL),
            ('load_forecasts', 4, 'load_kw', '负荷kW', 'double', 0, 'double', '', 0, NULL);
        CREATE TABLE rtdb_data_load_forecasts (
            _pos INTEGER PRIMARY KEY AUTOINCREMENT,
            c0 TEXT NOT NULL,
            c1 TEXT NOT NULL,
            c2 TEXT,
            c3 TEXT,
            c4 REAL
        );
        """
    )
    t0 = datetime(2026, 11, 28, 0, 0, tzinfo=timezone.utc)
    rows = []
    for i in range(672):
        ts = (t0 + timedelta(minutes=15 * i)).isoformat()
        rows.append(("LOAD-W", ts, "week_ahead", "2026-11-28T00:00:00Z", 185.5))
    for i in range(16):
        ts = (t0 + timedelta(minutes=15 * i)).isoformat()
        rows.append(("LOAD-U", ts, "ultrashort", "2026-11-28T00:00:00Z", 162.4))
    conn.executemany(
        "INSERT INTO rtdb_data_load_forecasts(c0,c1,c2,c3,c4) VALUES (?,?,?,?,?)", rows
    )
    conn.commit()
    conn.close()


def _seed_weather_native_db(path: Path) -> None:
    """构造标准 weather.db（含强下降风与寒潮暴雪低温场景）。"""
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE weather_forecasts (
            run_id TEXT NOT NULL,
            point_id TEXT NOT NULL,
            issued_at_utc TEXT NOT NULL,
            target_time_utc TEXT NOT NULL,
            horizon TEXT NOT NULL,
            wind_speed_mps REAL,
            temperature_c REAL,
            solar_radiation_wm2 REAL,
            PRIMARY KEY(run_id, target_time_utc)
        )
        """
    )
    t0 = datetime(2026, 11, 28, 0, 0, tzinfo=timezone.utc)
    rows = []
    for i in range(16):
        ts = (t0 + timedelta(minutes=15 * i)).isoformat()
        # 前 8 步强下降风，后 8 步寒潮暴雪低温
        ws = 14.2 if i < 8 else 3.8
        temp = -9.5 if i < 8 else -21.6
        irr = 420.0 if i < 8 else 110.0
        rows.append(("WTH-U", "P008", "2026-11-28T00:00:00Z", ts, "ultrashort", ws, temp, irr))
    conn.executemany("INSERT INTO weather_forecasts VALUES (?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    conn.close()


def test_default_workspace_db_paths_match_qinling_spec():
    assert str(DEFAULT_MODEL_DB).endswith(r"realtime\qinling\sqldb\model\devices.db")
    assert str(DEFAULT_RENEWGEN_DB).endswith(r"realtime\qinling\sqldb\forecast\renewgen.db")
    assert str(DEFAULT_LOAD_DB).endswith(r"realtime\qinling\sqldb\forecast\load.db")
    assert str(DEFAULT_WEATHER_DB).endswith(r"realtime\qinling\sqldb\forecast\weather.db")
    assert str(DEFAULT_SCHEDULE_DB).endswith(r"realtime\qinling\sqldb\schedule\schedule.db")


def test_real_devices_db_loads_qinling_grid_and_solves_milp():
    if not DEFAULT_MODEL_DB.is_file():
        return
    case, meta = GridModelReader(DEFAULT_MODEL_DB).load_case_from_devices_db()
    assert case is not None and meta["available"] is True
    assert len(case.generators) == 4
    assert meta["counts"]["wind_capacity_kw"] == 151.0
    assert meta["counts"]["pv_capacity_kw"] == 170.0
    assert len(case.batteries) == 8
    assert meta["counts"]["battery_capacity_kwh"] == 660.0
    assert len(case.hydrogen_systems) == 1
    # 使用真实 devices.db 模型直接跑通严格 HiGHS MILP 求解
    plan = HourlyPlanner(case, solver_name="highs").run_step()
    assert plan.status == "solved"
    assert len(plan.dispatch) == 16
    assert plan.security_report.passed is True


def test_schedule_db_is_native_rtdb_and_interoperates_with_rtdb_engine(tmp_path):
    sched_db = tmp_path / "schedule.db"
    store = ScheduleStore(sched_db)
    case = default_case()
    store.save_case(case)

    # 求解并保存一份日内计划，验证 schedule_dispatch_intervals 扁平标量宽表同步落盘
    plan = HourlyPlanner(case, solver_name="highs").run_step()
    store.save_plan(plan)

    info = inspect_rtdb_database(sched_db)
    assert info["exists"] is True
    assert info["storage_format"] == "native"
    table_names = {t["table_name"] for t in info["tables"]}
    assert {"plans", "schedule_dispatch_intervals", "module_modes", "control_state"}.issubset(table_names)

    # 使用通用 RTDB 接口读取扁平调度宽表
    intervals = rtdb_read_rows(sched_db, "schedule_dispatch_intervals", where={"plan_id": plan.plan_id}, order_by="step")
    assert len(intervals) == 16
    assert "wind_kw" in intervals[0] and "h2_level_kg" in intervals[0]

    # 使用通用 RTDB 接口按主键写入 station_meta
    written = rtdb_upsert_rows(
        sched_db,
        "station_meta",
        [{"id": 1, "station_name": "南极秦岭站 RTDB 写测试", "fuel_price_per_liter": 15.2, "updated_at": "2026-11-28T00:00:00Z"}],
    )
    assert written == 1
    meta_rows = rtdb_read_rows(sched_db, "station_meta", where={"id": 1})
    assert meta_rows[0]["station_name"] == "南极秦岭站 RTDB 写测试"

    # 若本机存在 D:\codex\rtdb，直接使用真实 RTDB SQLiteDatabase 引擎打开并验证读写互操作
    rtdb_root = Path(r"D:\codex\rtdb")
    if rtdb_root.is_dir():
        if str(rtdb_root) not in sys.path:
            sys.path.insert(0, str(rtdb_root))
        from core.sqlite_db import SQLiteDatabase

        rtdb = SQLiteDatabase(tmp_path, native_writable=True)
        try:
            tbl = rtdb.table("schedule_dispatch_intervals")
            row0 = tbl.get_by_pk((plan.plan_id, 0))
            assert row0 is not None
            assert row0["kind"] == "hourly"
            # 通过真实 RTDB 引擎执行按主键更新并读回校验
            meta_tbl = rtdb.table("station_meta")
            meta_tbl.kv.update(1, {"fuel_price_per_liter": 16.0})
            assert meta_tbl.get_by_pk(1)["fuel_price_per_liter"] == 16.0
        finally:
            rtdb.close()


def test_forecast_reader_supports_native_and_rtdb_managed_dbs_and_api(monkeypatch, tmp_path):
    ren_db = tmp_path / "renewgen.db"
    load_db = tmp_path / "load.db"
    wth_db = tmp_path / "weather.db"
    sched_db = tmp_path / "schedule.db"

    _seed_renewgen_native_db(ren_db)
    _seed_load_rtdb_managed_db(load_db)
    _seed_weather_native_db(wth_db)

    reader = ForecastDataSourceReader(renewgen_db=ren_db, load_db=load_db, weather_db=wth_db)
    temp_store = ScheduleStore(sched_db)
    temp_store.save_case(default_case())

    # 1. 验证 week_ahead 672×15m 自动聚合为 168×1h
    w_ren, ren_meta = reader.load_renewgen("weekly", 168, 60)
    assert ren_meta["available"] is True
    assert len(w_ren["wind_kw"]) == 168 and w_ren["wind_kw"][0] == 176.0
    assert len(w_ren["pv_kw"]) == 168 and w_ren["pv_kw"][0] == 88.0

    # 2. 验证 RTDB 托管分表格式 load.db 读取与聚合
    w_load, load_meta = reader.load_load("weekly", 168, 60)
    assert load_meta["available"] is True
    assert load_meta["storage_format"] == "rtdb_managed"
    assert len(w_load) == 168 and w_load[0] == 185.5

    # 3. 验证 weather.db 读取与强风/暴雪走廊自动识别
    u_wth, wth_meta = reader.load_weather("intraday", 16, 15)
    assert wth_meta["available"] is True
    assert u_wth["source"] == "rtdb_sqlite"
    assert u_wth["wind_speed_ms"][0] == 14.2
    assert u_wth["temperature_c"][-1] == -21.6
    kinds = {w["kind"] for w in u_wth["windows"]}
    assert {"katabatic_wind", "blizzard"}.issubset(kinds)

    # 4. 验证 FastAPI 数据源同步与 RTDB 读写 API
    monkeypatch.setattr(routes_mod, "store", temp_store)
    monkeypatch.setattr(routes_mod, "forecast_reader", reader)
    client = TestClient(app)

    status = client.get("/api/datasources/status").json()
    assert status["renewgen"]["exists"] is True
    assert status["load"]["storage_format"] == "rtdb_managed"
    assert status["schedule"]["storage_format"] == "native"

    sync_resp = client.post(
        "/api/datasources/sync-forecast",
        json={"module": "intraday", "apply_to_case": True},
    )
    assert sync_resp.status_code == 200
    sync_body = sync_resp.json()
    assert sync_body["input_forecast"]["demand_kw"][0] == 162.4
    assert sync_body["input_forecast"]["wind_kw"][0] == 155.0

    # RTDB 表读取（兼容 load.db 的托管分表）
    rtdb_load = client.get("/api/rtdb/table/load_forecasts?db=load&limit=5").json()
    assert rtdb_load["count"] == 5
    assert rtdb_load["rows"][0]["load_kw"] in (185.5, 162.4)

    # RTDB 外部预测库强制只读保护（403）
    forbid = client.post(
        "/api/rtdb/table/load_forecasts/upsert",
        json={"db": "load", "rows": [{"run_id": "X", "target_time_utc": "T"}]},
    )
    assert forbid.status_code == 403

    # RTDB schedule.db 允许按主键写入
    ok_write = client.post(
        "/api/rtdb/table/station_meta/upsert",
        json={
            "db": "schedule",
            "rows": [{"id": 1, "station_name": "秦岭RTDB接口写入", "fuel_price_per_liter": 14.8, "updated_at": "2026-11-28T00:00:00Z"}],
        },
    )
    assert ok_write.status_code == 200
    assert ok_write.json()["written"] == 1


def test_missing_dbs_auto_create_empty_schemas_without_fake_data(monkeypatch, tmp_path):
    """验证数据库或表不存在时自动构造标准表结构，且表内零假数据、所有接口严格返回空态不造假。"""
    ren_db = tmp_path / "missing_renewgen.db"
    load_db = tmp_path / "missing_load.db"
    wth_db = tmp_path / "missing_weather.db"
    dev_db = tmp_path / "missing_devices.db"
    sched_db = tmp_path / "missing_schedule.db"

    reader = ForecastDataSourceReader(renewgen_db=ren_db, load_db=load_db, weather_db=wth_db)
    m_reader = GridModelReader(model_db=dev_db)
    empty_store = ScheduleStore(sched_db)

    # 1. 全部 5 个原本不存在的数据库均已自动构造文件与标准表结构（且表行数为 0）
    assert ren_db.is_file() and load_db.is_file() and wth_db.is_file() and dev_db.is_file() and sched_db.is_file()
    assert "renewgen_forecasts" in {t["table_name"] for t in inspect_rtdb_database(ren_db)["tables"]}
    assert "load_forecasts" in {t["table_name"] for t in inspect_rtdb_database(load_db)["tables"]}
    assert "weather_forecasts" in {t["table_name"] for t in inspect_rtdb_database(wth_db)["tables"]}
    dev_tables = {t["table_name"] for t in inspect_rtdb_database(dev_db)["tables"]}
    assert {"Model", "ACGenerator", "ACDieselGen", "ACStorageGen", "AcE2Hydro", "HydroStorage", "Hydro2DcE"}.issubset(dev_tables)

    # 2. 空表严禁返回任何虚假曲线或设备
    ren, ren_meta = reader.load_renewgen("weekly", 168, 60)
    assert ren is None and ren_meta["available"] is False
    wth, wth_meta = reader.load_weather("weekly", 168, 60)
    assert wth is None and wth_meta["available"] is False
    case, case_meta = m_reader.load_case_from_devices_db()
    assert case is None and case_meta["available"] is False

    # 3. API 在空库场景下严格零造假：快照与只读接口返回 None/[]，重置返回 503
    monkeypatch.setattr(routes_mod, "store", empty_store)
    monkeypatch.setattr(routes_mod, "forecast_reader", reader)
    monkeypatch.setattr(routes_mod, "model_reader", m_reader)
    client = TestClient(app)

    snap = client.get("/api/dashboard/snapshot").json()
    assert snap["case"] is None
    assert snap["runtime_state"] is None
    assert snap["plans"] == {"weekly": None, "daily": None, "hourly": None}
    assert snap["weather"] == {"weekly": None, "daily": None, "hourly": None}
    assert client.get("/api/modules/weekly/modes").json()["modes"] == []
    assert client.post("/api/case/reset").status_code == 503

    # 4. 前端代码严禁出现伪造实时电气遥测字面量
    portal_js = (Path(__file__).resolve().parents[1] / "web" / "portal" / "portal.js").read_text(encoding="utf-8")
    assert "50.00 Hz" not in portal_js
    assert "400V / 50Hz" not in portal_js


def test_existing_non_empty_external_dbs_are_never_mutated_by_readers(tmp_path):
    """验证已存在且非空的外部四库（devices/renewgen/load/weather）被只读解析器打开时，绝不执行 DDL 或改写元数据。"""
    ren_db = tmp_path / "renewgen.db"
    load_db = tmp_path / "load.db"
    wth_db = tmp_path / "weather.db"
    dev_db = tmp_path / "devices.db"

    _seed_renewgen_native_db(ren_db)
    _seed_load_rtdb_managed_db(load_db)
    _seed_weather_native_db(wth_db)
    # 构造最小非空外部 devices.db（刻意不含 rtdb_schema_* 与其余表）
    conn_dev = sqlite3.connect(dev_db)
    conn_dev.execute("CREATE TABLE custom_external_marker (id INTEGER PRIMARY KEY, note TEXT)")
    conn_dev.execute("INSERT INTO custom_external_marker VALUES (1, 'readonly-external')")
    conn_dev.commit()
    conn_dev.close()

    before_bytes = {p.name: p.read_bytes() for p in (ren_db, load_db, wth_db, dev_db)}

    reader = ForecastDataSourceReader(renewgen_db=ren_db, load_db=load_db, weather_db=wth_db)
    reader.ensure_schemas()
    m_reader = GridModelReader(model_db=dev_db)
    m_reader.ensure_schema()

    # 正常只读查询仍然完全可用
    w_ren, ren_meta = reader.load_renewgen("intraday", 16, 15)
    assert ren_meta["available"] is True and w_ren is not None
    u_wth, wth_meta = reader.load_weather("intraday", 16, 15)
    assert wth_meta["available"] is True and u_wth is not None

    # 四个外部库字节内容必须 100% 逐字节保持原样，绝无新增表或元数据改写
    for p in (ren_db, load_db, wth_db, dev_db):
        assert p.read_bytes() == before_bytes[p.name], f"只读解析器意外改写了已存在的外部库：{p.name}"


def test_rtdb_upsert_rows_uses_begin_immediate_and_retries_on_busy(tmp_path):
    """验证 rtdb_upsert_rows 在短时锁竞争与瞬时 SQLITE_BUSY 错误下可通过 BEGIN IMMEDIATE + 退避重试成功写入。"""
    import threading
    import time
    from common import rtdb_adapter

    # 1. 验证重试辅助函数在瞬时 locked 后自动成功，非锁错误立即透传
    calls = [0]

    def _flaky():
        calls[0] += 1
        if calls[0] < 3:
            raise sqlite3.OperationalError("database is locked")
        return 42

    assert rtdb_adapter._run_sqlite_write_with_retry(_flaky, max_attempts=5, base_delay=0.005) == 42
    assert calls[0] == 3

    # 2. 验证真实短时写锁竞争下 rtdb_upsert_rows 成功提交
    sched_db = tmp_path / "schedule.db"
    store = ScheduleStore(sched_db)
    store.save_case(default_case())

    lock_ready = threading.Event()

    def _hold_write_lock():
        con = sqlite3.connect(sched_db, timeout=5)
        try:
            con.execute("BEGIN IMMEDIATE")
            lock_ready.set()
            time.sleep(0.12)
            con.rollback()
        finally:
            con.close()

    t = threading.Thread(target=_hold_write_lock, daemon=True)
    t.start()
    assert lock_ready.wait(timeout=2.0)
    written = rtdb_upsert_rows(
        sched_db,
        "station_meta",
        [{"id": 1, "station_name": "并发重试验证", "fuel_price_per_liter": 15.8, "updated_at": "2026-12-07T00:00:00Z"}],
    )
    t.join(timeout=2.0)
    assert written == 1
    rows = rtdb_read_rows(sched_db, "station_meta", where={"id": 1})
    assert rows[0]["station_name"] == "并发重试验证"
