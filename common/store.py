from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from .schemas import (
    Battery,
    CaseData,
    ControlEvent,
    ControlState,
    DieselGenerator,
    FlexibleLoad,
    Forecast,
    FuelCurvePoint,
    GridConnection,
    GridSecurityConfig,
    HydrogenSystem,
    ModuleLogEntry,
    ModuleModeConfig,
    ModuleName,
    ModuleRunRecord,
    PlanResult,
    Renewable,
    RuntimeState,
)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS station_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    station_name TEXT NOT NULL,
    fuel_price_per_liter REAL NOT NULL DEFAULT 14.5,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS diesel_generators (
    id TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fuel_curve_points (
    generator_id TEXT NOT NULL REFERENCES diesel_generators(id) ON DELETE CASCADE,
    point_index INTEGER NOT NULL,
    power_kw REAL NOT NULL,
    liters_per_hour REAL NOT NULL,
    PRIMARY KEY (generator_id, point_index)
);
CREATE TABLE IF NOT EXISTS renewables (
    id TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS batteries (
    id TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS hydrogen_systems (
    id TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS flexible_loads (
    id TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS grid_connections (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS security_configs (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS forecasts (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runtime_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    payload TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS plans (
    plan_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    horizon_steps INTEGER NOT NULL,
    interval_minutes INTEGER NOT NULL,
    status TEXT NOT NULL,
    solver TEXT NOT NULL,
    objective REAL,
    mip_gap REAL,
    elapsed_seconds REAL NOT NULL,
    total_liters REAL NOT NULL,
    created_at TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_plans_kind_created ON plans(kind, created_at DESC);
CREATE TABLE IF NOT EXISTS control_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    auto_hourly_enabled INTEGER NOT NULL DEFAULT 1,
    last_published_plan_id TEXT,
    last_executed_plan_id TEXT,
    active_weekly_plan_id TEXT,
    active_daily_plan_id TEXT
);
CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    plan_id TEXT,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS module_modes (
    module TEXT NOT NULL,
    mode_id TEXT NOT NULL,
    name TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY (module, mode_id)
);
CREATE TABLE IF NOT EXISTS module_runs (
    run_id TEXT PRIMARY KEY,
    module TEXT NOT NULL,
    mode_id TEXT NOT NULL,
    status TEXT NOT NULL,
    total_liters REAL NOT NULL,
    created_at TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_module_runs_lookup ON module_runs(module, mode_id, created_at DESC);
CREATE TABLE IF NOT EXISTS module_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    module TEXT NOT NULL,
    mode_id TEXT,
    run_id TEXT,
    level TEXT NOT NULL DEFAULT 'INFO',
    event TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_module_logs_lookup ON module_logs(module, id DESC);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ScheduleStore:
    """共享 SQLite 持久化仓库，支持风-光-氢-储-柴-荷资产、三层计划、实时状态与审计日志。"""

    def __init__(self, db_path: str | Path | None = None):
        default_path = Path(__file__).resolve().parents[1] / "data" / "schedule.db"
        self.db_path = Path(db_path or os.getenv("SCHEDULE_DB_PATH", default_path))
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=30, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def _initialize(self) -> None:
        with self._lock, self._connect() as connection:
            connection.executescript(SCHEMA_SQL)
            # 兼容既有数据库升级补齐 control_state 新列
            cols = {row["name"] for row in connection.execute("PRAGMA table_info(control_state)").fetchall()}
            if "active_weekly_plan_id" not in cols:
                connection.execute("ALTER TABLE control_state ADD COLUMN active_weekly_plan_id TEXT")
            if "active_daily_plan_id" not in cols:
                connection.execute("ALTER TABLE control_state ADD COLUMN active_daily_plan_id TEXT")
            connection.execute("INSERT OR IGNORE INTO control_state(id) VALUES (1)")
            connection.commit()

    def save_case(self, case: CaseData) -> None:
        timestamp = _now()
        with self._lock, self._connect() as connection:
            connection.execute("DELETE FROM fuel_curve_points")
            for table in ("diesel_generators", "renewables", "batteries", "hydrogen_systems", "flexible_loads"):
                connection.execute(f"DELETE FROM {table}")
            connection.execute(
                "INSERT OR REPLACE INTO station_meta(id,station_name,fuel_price_per_liter,updated_at) VALUES(1,?,?,?)",
                (case.station_name, case.fuel_price_per_liter, timestamp),
            )
            for generator in case.generators:
                connection.execute(
                    "INSERT INTO diesel_generators(id,payload,updated_at) VALUES(?,?,?)",
                    (generator.id, generator.model_dump_json(), timestamp),
                )
                connection.executemany(
                    "INSERT INTO fuel_curve_points(generator_id,point_index,power_kw,liters_per_hour) VALUES(?,?,?,?)",
                    [(generator.id, index, point.power_kw, point.liters_per_hour) for index, point in enumerate(generator.fuel_curve)],
                )
            for table, values in (
                ("renewables", case.renewables),
                ("batteries", case.batteries),
                ("hydrogen_systems", case.hydrogen_systems),
                ("flexible_loads", case.flexible_loads),
            ):
                connection.executemany(
                    f"INSERT INTO {table}(id,payload,updated_at) VALUES(?,?,?)",
                    [(item.id, item.model_dump_json(), timestamp) for item in values],
                )
            connection.execute(
                "INSERT OR REPLACE INTO grid_connections(id,payload,updated_at) VALUES(1,?,?)",
                (case.grid.model_dump_json(), timestamp),
            )
            connection.execute(
                "INSERT OR REPLACE INTO security_configs(id,payload,updated_at) VALUES(1,?,?)",
                (case.security.model_dump_json(), timestamp),
            )
            connection.execute(
                "INSERT OR REPLACE INTO forecasts(id,payload,updated_at) VALUES(1,?,?)",
                (case.forecast.model_dump_json(), timestamp),
            )
            connection.commit()

    def load_case(self) -> CaseData | None:
        with self._lock, self._connect() as connection:
            generator_rows = connection.execute("SELECT payload FROM diesel_generators ORDER BY id").fetchall()
            grid_row = connection.execute("SELECT payload FROM grid_connections WHERE id=1").fetchone()
            forecast_row = connection.execute("SELECT payload FROM forecasts WHERE id=1").fetchone()
            if not generator_rows or grid_row is None or forecast_row is None:
                return None

            meta_row = connection.execute("SELECT station_name, fuel_price_per_liter FROM station_meta WHERE id=1").fetchone()
            security_row = connection.execute("SELECT payload FROM security_configs WHERE id=1").fetchone()

            generators = [DieselGenerator.model_validate_json(row["payload"]) for row in generator_rows]
            points = connection.execute(
                "SELECT generator_id,point_index,power_kw,liters_per_hour FROM fuel_curve_points ORDER BY generator_id,point_index"
            ).fetchall()
            point_map: dict[str, list[FuelCurvePoint]] = {}
            for row in points:
                point_map.setdefault(row["generator_id"], []).append(
                    FuelCurvePoint(power_kw=row["power_kw"], liters_per_hour=row["liters_per_hour"])
                )
            generators = [generator.model_copy(update={"fuel_curve": point_map.get(generator.id, generator.fuel_curve)}) for generator in generators]

            renewables = [Renewable.model_validate_json(row["payload"]) for row in connection.execute("SELECT payload FROM renewables ORDER BY id")]
            batteries = [Battery.model_validate_json(row["payload"]) for row in connection.execute("SELECT payload FROM batteries ORDER BY id")]
            hydrogens = [HydrogenSystem.model_validate_json(row["payload"]) for row in connection.execute("SELECT payload FROM hydrogen_systems ORDER BY id")]
            flexible_loads = [FlexibleLoad.model_validate_json(row["payload"]) for row in connection.execute("SELECT payload FROM flexible_loads ORDER BY id")]

            return CaseData(
                station_name=meta_row["station_name"] if meta_row else "南极秦岭站高比例新能源微电网",
                fuel_price_per_liter=float(meta_row["fuel_price_per_liter"]) if meta_row else generators[0].fuel_price_per_liter,
                generators=generators,
                renewables=renewables,
                batteries=batteries,
                hydrogen_systems=hydrogens,
                flexible_loads=flexible_loads,
                grid=GridConnection.model_validate_json(grid_row["payload"]),
                security=GridSecurityConfig.model_validate_json(security_row["payload"]) if security_row else GridSecurityConfig(),
                forecast=Forecast.model_validate_json(forecast_row["payload"]),
            )

    def save_runtime_state(self, state: RuntimeState) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO runtime_state(id,payload,updated_at) VALUES(1,?,?)",
                (state.model_dump_json(), _now()),
            )
            connection.commit()

    def load_runtime_state(self) -> RuntimeState | None:
        with self._lock, self._connect() as connection:
            row = connection.execute("SELECT payload FROM runtime_state WHERE id=1").fetchone()
            return None if row is None else RuntimeState.model_validate_json(row["payload"])

    def save_plan(self, plan: PlanResult) -> None:
        report = plan.solver_report
        with self._lock, self._connect() as connection:
            connection.execute(
                """INSERT OR REPLACE INTO plans
                (plan_id,kind,horizon_steps,interval_minutes,status,solver,objective,mip_gap,elapsed_seconds,total_liters,created_at,payload)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    plan.plan_id,
                    plan.kind.value,
                    plan.horizon_steps,
                    plan.interval_minutes,
                    plan.status,
                    report.solver,
                    report.objective,
                    report.mip_gap,
                    report.elapsed_seconds,
                    plan.fuel_summary.total_liters,
                    plan.created_at,
                    plan.model_dump_json(),
                ),
            )
            connection.commit()

    def get_plan(self, plan_id: str) -> PlanResult | None:
        with self._lock, self._connect() as connection:
            row = connection.execute("SELECT payload FROM plans WHERE plan_id=?", (plan_id,)).fetchone()
            return None if row is None else PlanResult.model_validate_json(row["payload"])

    def list_plans(self, kind: str | None = None, limit: int = 20) -> list[PlanResult]:
        with self._lock, self._connect() as connection:
            if kind:
                rows = connection.execute(
                    "SELECT payload FROM plans WHERE kind=? ORDER BY created_at DESC LIMIT ?", (kind, limit)
                ).fetchall()
            else:
                rows = connection.execute("SELECT payload FROM plans ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
            return [PlanResult.model_validate_json(row["payload"]) for row in rows]

    def control_state(self) -> ControlState:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT auto_hourly_enabled,last_published_plan_id,last_executed_plan_id,active_weekly_plan_id,active_daily_plan_id FROM control_state WHERE id=1"
            ).fetchone()
            if row is None:
                return ControlState()
            return ControlState(
                auto_hourly_enabled=bool(row["auto_hourly_enabled"]),
                last_published_plan_id=row["last_published_plan_id"],
                last_executed_plan_id=row["last_executed_plan_id"],
                active_weekly_plan_id=row["active_weekly_plan_id"],
                active_daily_plan_id=row["active_daily_plan_id"],
            )

    def update_control(self, state: ControlState) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                """UPDATE control_state
                SET auto_hourly_enabled=?,last_published_plan_id=?,last_executed_plan_id=?,active_weekly_plan_id=?,active_daily_plan_id=?
                WHERE id=1""",
                (
                    int(state.auto_hourly_enabled),
                    state.last_published_plan_id,
                    state.last_executed_plan_id,
                    state.active_weekly_plan_id,
                    state.active_daily_plan_id,
                ),
            )
            connection.commit()

    def add_event(self, event: ControlEvent) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT INTO audit_events(action,plan_id,detail,created_at) VALUES(?,?,?,?)",
                (event.action, event.plan_id, event.detail, event.created_at),
            )
            connection.commit()

    def list_events(self, limit: int = 100) -> list[ControlEvent]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT action,plan_id,detail,created_at FROM audit_events ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [
                ControlEvent(action=row["action"], plan_id=row["plan_id"], detail=row["detail"], created_at=row["created_at"])
                for row in rows
            ]

    # ==================== 三模块多计算模式隔离持久化 ====================

    def save_module_mode(self, mode: ModuleModeConfig) -> None:
        ts = mode.updated_at or _now()
        stored = mode.model_copy(update={"updated_at": ts})
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT OR REPLACE INTO module_modes(module,mode_id,name,updated_at,payload) VALUES(?,?,?,?,?)",
                (stored.module.value, stored.mode_id, stored.name, ts, stored.model_dump_json()),
            )
            connection.commit()

    def get_module_mode(self, module: str, mode_id: str) -> ModuleModeConfig | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM module_modes WHERE module=? AND mode_id=?", (module, mode_id)
            ).fetchone()
            return None if row is None else ModuleModeConfig.model_validate_json(row["payload"])

    def list_module_modes(self, module: str) -> list[ModuleModeConfig]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM module_modes WHERE module=? ORDER BY rowid ASC", (module,)
            ).fetchall()
            return [ModuleModeConfig.model_validate_json(row["payload"]) for row in rows]

    def delete_module_mode(self, module: str, mode_id: str) -> bool:
        with self._lock, self._connect() as connection:
            cur = connection.execute("DELETE FROM module_modes WHERE module=? AND mode_id=?", (module, mode_id))
            connection.commit()
            return cur.rowcount > 0

    def save_module_run(self, record: ModuleRunRecord) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                """INSERT OR REPLACE INTO module_runs(run_id,module,mode_id,status,total_liters,created_at,payload)
                VALUES(?,?,?,?,?,?,?)""",
                (
                    record.run_id,
                    record.module.value,
                    record.mode_id,
                    record.status,
                    record.fuel_summary.total_liters,
                    record.created_at,
                    record.model_dump_json(),
                ),
            )
            connection.commit()

    def latest_module_run(self, module: str, mode_id: str | None = None) -> ModuleRunRecord | None:
        with self._lock, self._connect() as connection:
            if mode_id:
                row = connection.execute(
                    "SELECT payload FROM module_runs WHERE module=? AND mode_id=? ORDER BY created_at DESC LIMIT 1",
                    (module, mode_id),
                ).fetchone()
            else:
                row = connection.execute(
                    "SELECT payload FROM module_runs WHERE module=? ORDER BY created_at DESC LIMIT 1", (module,)
                ).fetchone()
            return None if row is None else ModuleRunRecord.model_validate_json(row["payload"])

    def list_module_runs(self, module: str, mode_id: str | None = None, limit: int = 30) -> list[ModuleRunRecord]:
        with self._lock, self._connect() as connection:
            if mode_id:
                rows = connection.execute(
                    "SELECT payload FROM module_runs WHERE module=? AND mode_id=? ORDER BY created_at DESC LIMIT ?",
                    (module, mode_id, limit),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT payload FROM module_runs WHERE module=? ORDER BY created_at DESC LIMIT ?",
                    (module, limit),
                ).fetchall()
            return [ModuleRunRecord.model_validate_json(row["payload"]) for row in rows]

    def add_module_log(self, entry: ModuleLogEntry) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT INTO module_logs(module,mode_id,run_id,level,event,message,created_at) VALUES(?,?,?,?,?,?,?)",
                (entry.module.value, entry.mode_id, entry.run_id, entry.level, entry.event, entry.message, entry.created_at),
            )
            connection.commit()

    def list_module_logs(self, module: str, mode_id: str | None = None, limit: int = 120) -> list[ModuleLogEntry]:
        with self._lock, self._connect() as connection:
            if mode_id:
                rows = connection.execute(
                    "SELECT id,module,mode_id,run_id,level,event,message,created_at FROM module_logs WHERE module=? AND mode_id=? ORDER BY id DESC LIMIT ?",
                    (module, mode_id, limit),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT id,module,mode_id,run_id,level,event,message,created_at FROM module_logs WHERE module=? ORDER BY id DESC LIMIT ?",
                    (module, limit),
                ).fetchall()
            return [
                ModuleLogEntry(
                    id=row["id"],
                    module=ModuleName(row["module"]),
                    mode_id=row["mode_id"],
                    run_id=row["run_id"],
                    level=row["level"],
                    event=row["event"],
                    message=row["message"],
                    created_at=row["created_at"],
                )
                for row in rows
            ]
