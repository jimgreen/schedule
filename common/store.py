from __future__ import annotations

import json
import os
import queue
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from .rtdb_adapter import DEFAULT_SCHEDULE_DB, sync_rtdb_native_catalog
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
    ModuleControlState,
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
CREATE TABLE IF NOT EXISTS schedule_dispatch_intervals (
    plan_id TEXT NOT NULL,
    step INTEGER NOT NULL,
    kind TEXT NOT NULL,
    mode_id TEXT NOT NULL DEFAULT 'default',
    interval_minutes INTEGER NOT NULL,
    demand_kw REAL NOT NULL DEFAULT 0,
    wind_kw REAL NOT NULL DEFAULT 0,
    pv_kw REAL NOT NULL DEFAULT 0,
    renewable_kw REAL NOT NULL DEFAULT 0,
    diesel_kw REAL NOT NULL DEFAULT 0,
    fuel_lph REAL NOT NULL DEFAULT 0,
    battery_net_kw REAL NOT NULL DEFAULT 0,
    soc_pct REAL NOT NULL DEFAULT 0,
    electrolyzer_kw REAL NOT NULL DEFAULT 0,
    fuel_cell_kw REAL NOT NULL DEFAULT 0,
    h2_level_kg REAL NOT NULL DEFAULT 0,
    h2_level_pct REAL NOT NULL DEFAULT 0,
    h2_produced_kg REAL NOT NULL DEFAULT 0,
    h2_consumed_kg REAL NOT NULL DEFAULT 0,
    flex_load_kw REAL NOT NULL DEFAULT 0,
    reserve_kw REAL NOT NULL DEFAULT 0,
    reserve_required_kw REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    PRIMARY KEY (plan_id, step)
);
CREATE INDEX IF NOT EXISTS idx_dispatch_intervals_kind ON schedule_dispatch_intervals(kind, created_at DESC);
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
    payload TEXT NOT NULL,
    summary_json TEXT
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
CREATE TABLE IF NOT EXISTS module_control_state (
    module TEXT PRIMARY KEY,
    auto_enabled INTEGER NOT NULL DEFAULT 1,
    active_mode_id TEXT,
    published_run_id TEXT,
    last_executed_run_id TEXT,
    updated_at TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ScheduleStore:
    """共享 SQLite 持久化仓库，支持风-光-氢-储-柴-荷资产、三层计划、实时状态与审计日志。"""

    def __init__(self, db_path: str | Path | None = None):
        env_path = os.getenv("SCHEDULE_DB_PATH")
        self.db_path = Path(db_path) if db_path is not None else (Path(env_path) if env_path else DEFAULT_SCHEDULE_DB)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._sub_lock = threading.RLock()
        self._log_subscribers: list[tuple[str, queue.Queue[dict]]] = []
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=30, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection

    def _initialize(self) -> None:
        with self._lock, self._connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            connection.executescript(SCHEMA_SQL)
            # 兼容既有数据库升级补齐 control_state 新列
            cols = {row["name"] for row in connection.execute("PRAGMA table_info(control_state)").fetchall()}
            if "active_weekly_plan_id" not in cols:
                connection.execute("ALTER TABLE control_state ADD COLUMN active_weekly_plan_id TEXT")
            if "active_daily_plan_id" not in cols:
                connection.execute("ALTER TABLE control_state ADD COLUMN active_daily_plan_id TEXT")
            # 兼容既有数据库升级补齐 module_runs 轻量摘要列（避免列表查询反复反序列化 600KB dispatch）
            mr_cols = {row["name"] for row in connection.execute("PRAGMA table_info(module_runs)").fetchall()}
            if "summary_json" not in mr_cols:
                connection.execute("ALTER TABLE module_runs ADD COLUMN summary_json TEXT")
            # 兼容既有数据库升级补齐 schedule_dispatch_intervals 新列
            iv_cols = {row["name"] for row in connection.execute("PRAGMA table_info(schedule_dispatch_intervals)").fetchall()}
            for col_name in ("renewable_kw", "h2_level_pct", "h2_produced_kg", "h2_consumed_kg"):
                if col_name not in iv_cols:
                    connection.execute(f"ALTER TABLE schedule_dispatch_intervals ADD COLUMN {col_name} REAL NOT NULL DEFAULT 0")
            connection.execute("INSERT OR IGNORE INTO control_state(id) VALUES (1)")
            ts_init = _now()
            for mod_key in ("weekly", "daily", "intraday"):
                connection.execute(
                    "INSERT OR IGNORE INTO module_control_state(module,auto_enabled,updated_at) VALUES(?,1,?)",
                    (mod_key, ts_init),
                )
            sync_rtdb_native_catalog(
                connection,
                database_name=self.db_path.stem or "schedule",
                database_label="秦岭站微电网调度计划",
            )
            connection.commit()

    @staticmethod
    def _write_dispatch_intervals(
        connection: sqlite3.Connection,
        plan_id: str,
        kind: str,
        mode_id: str,
        interval_minutes: int,
        dispatch_rows: list[dict],
        created_at: str,
    ) -> None:
        """同步写入 RTDB 友好的扁平标量调度明细宽表，供 AGC / SCADA / RTDB 下游直接查询。"""
        connection.execute("DELETE FROM schedule_dispatch_intervals WHERE plan_id=?", (plan_id,))
        records = []
        for idx, row in enumerate(dispatch_rows):
            step = int(row.get("step", idx))
            demand_kw = float(row.get("demand_kw", 0.0))
            wind_kw = float(row.get("renewables", {}).get("wind", 0.0))
            pv_kw = float(row.get("renewables", {}).get("pv", 0.0))
            renewable_kw = float(row.get("renewable_total_kw", wind_kw + pv_kw))
            diesel_kw = sum(float(g.get("power_kw", 0.0)) for g in (row.get("generators") or {}).values())
            fuel_lph = sum(float(g.get("fuel_lph", 0.0)) for g in (row.get("generators") or {}).values())
            bats = list((row.get("batteries") or {}).values())
            bat_net_kw = sum(float(b.get("discharge_kw", 0.0)) - float(b.get("charge_kw", 0.0)) for b in bats)
            if "battery_soc_weighted_pct" in row:
                soc_pct = float(row["battery_soc_weighted_pct"])
            else:
                soc_pct = (sum(float(b.get("soc_pct", 0.0)) for b in bats) / len(bats)) if bats else 0.0
            h2s = list((row.get("hydrogen") or {}).values())
            ely_kw = sum(float(h.get("electrolyzer_kw", 0.0)) for h in h2s)
            fc_kw = sum(float(h.get("fuel_cell_kw", 0.0)) for h in h2s)
            h2_kg = float(h2s[0].get("level_kg", 0.0)) if h2s else 0.0
            h2_pct = float(h2s[0].get("level_pct", 0.0)) if h2s else 0.0
            h2_prod = sum(float(h.get("h2_produced_kg", 0.0)) for h in h2s)
            h2_cons = sum(float(h.get("h2_consumed_kg", 0.0)) for h in h2s)
            flex_kw = sum(float(v) for v in (row.get("flexible_loads") or {}).values())
            res_kw = float(row.get("reserve_kw", 0.0))
            res_req_kw = float(row.get("reserve_required_kw", 0.0))
            records.append(
                (
                    plan_id, step, kind, mode_id, int(interval_minutes),
                    round(demand_kw, 3), round(wind_kw, 3), round(pv_kw, 3), round(renewable_kw, 3),
                    round(diesel_kw, 3), round(fuel_lph, 3),
                    round(bat_net_kw, 3), round(soc_pct, 2),
                    round(ely_kw, 3), round(fc_kw, 3), round(h2_kg, 3), round(h2_pct, 2),
                    round(h2_prod, 4), round(h2_cons, 4),
                    round(flex_kw, 3), round(res_kw, 3), round(res_req_kw, 3),
                    created_at,
                )
            )
        if records:
            connection.executemany(
                """INSERT OR REPLACE INTO schedule_dispatch_intervals(
                    plan_id, step, kind, mode_id, interval_minutes,
                    demand_kw, wind_kw, pv_kw, renewable_kw, diesel_kw, fuel_lph,
                    battery_net_kw, soc_pct, electrolyzer_kw, fuel_cell_kw,
                    h2_level_kg, h2_level_pct, h2_produced_kg, h2_consumed_kg,
                    flex_load_kw, reserve_kw, reserve_required_kw, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                records,
            )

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
        with self._connect() as connection:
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
        with self._connect() as connection:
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
            self._write_dispatch_intervals(
                connection,
                plan_id=plan.plan_id,
                kind=plan.kind.value,
                mode_id="default",
                interval_minutes=plan.interval_minutes,
                dispatch_rows=plan.dispatch,
                created_at=plan.created_at,
            )
            connection.commit()

    def get_plan(self, plan_id: str) -> PlanResult | None:
        with self._connect() as connection:
            row = connection.execute("SELECT payload FROM plans WHERE plan_id=?", (plan_id,)).fetchone()
            return None if row is None else PlanResult.model_validate_json(row["payload"])

    def get_plan_dict(self, plan_id: str) -> dict | None:
        """零 Pydantic 校验直接读取 plans.payload 字典，供只读摘要与分页切片极速访问。"""
        with self._connect() as connection:
            row = connection.execute("SELECT payload FROM plans WHERE plan_id=?", (plan_id,)).fetchone()
            return None if row is None else json.loads(row["payload"])

    def list_plans(self, kind: str | None = None, limit: int = 20) -> list[PlanResult]:
        with self._connect() as connection:
            if kind:
                rows = connection.execute(
                    "SELECT payload FROM plans WHERE kind=? ORDER BY created_at DESC LIMIT ?", (kind, limit)
                ).fetchall()
            else:
                rows = connection.execute("SELECT payload FROM plans ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
            return [PlanResult.model_validate_json(row["payload"]) for row in rows]

    def latest_plan_meta(self, kind: str) -> dict | None:
        """零 dispatch 反序列化读取 plans 表中指定层级的最新记录元信息。"""
        with self._connect() as connection:
            row = connection.execute(
                """SELECT plan_id,kind,horizon_steps,interval_minutes,status,solver,
                          objective,mip_gap,elapsed_seconds,total_liters,created_at
                   FROM plans WHERE kind=? ORDER BY created_at DESC LIMIT 1""",
                (kind,),
            ).fetchone()
            return dict(row) if row is not None else None

    def control_state(self) -> ControlState:
        with self._connect() as connection:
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
        with self._connect() as connection:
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
        with self._connect() as connection:
            row = connection.execute(
                "SELECT payload FROM module_modes WHERE module=? AND mode_id=?", (module, mode_id)
            ).fetchone()
            return None if row is None else ModuleModeConfig.model_validate_json(row["payload"])

    def list_module_modes(self, module: str) -> list[ModuleModeConfig]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM module_modes WHERE module=? ORDER BY rowid ASC", (module,)
            ).fetchall()
            return [ModuleModeConfig.model_validate_json(row["payload"]) for row in rows]

    def list_module_mode_briefs(self, module: str) -> list[dict[str, str]]:
        """零大 payload 反序列化读取模块计算模式 ID 与名称清单。"""
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT mode_id, name, updated_at FROM module_modes WHERE module=? ORDER BY rowid ASC",
                (module,),
            ).fetchall()
            return [
                {"mode_id": str(row["mode_id"]), "name": str(row["name"]), "updated_at": str(row["updated_at"])}
                for row in rows
            ]

    def delete_module_mode(self, module: str, mode_id: str) -> bool:
        with self._lock, self._connect() as connection:
            cur = connection.execute("DELETE FROM module_modes WHERE module=? AND mode_id=?", (module, mode_id))
            connection.commit()
            return cur.rowcount > 0

    @staticmethod
    def _build_run_summary_dict(record: ModuleRunRecord) -> dict:
        em = record.energy_metrics
        total_load = em.total_load_kwh if em.total_load_kwh > 0 else round(em.total_demand_kwh + em.total_flexible_load_kwh, 2)
        cm = record.coordination_metrics or {}
        return {
            "run_id": record.run_id,
            "module": record.module.value,
            "mode_id": record.mode_id,
            "mode_name": record.mode_name,
            "parent_run_id": record.parent_run_id,
            "parent_module": record.parent_module,
            "status": record.status,
            "solver": record.solver,
            "objective": record.objective,
            "mip_gap": record.mip_gap,
            "elapsed_seconds": record.elapsed_seconds,
            "horizon_steps": record.horizon_steps,
            "interval_minutes": record.interval_minutes,
            "total_load_kwh": total_load,
            "renewable_used_kwh": em.total_renewable_used_kwh,
            "diesel_generation_kwh": em.diesel_generation_kwh,
            "curtailment_kwh": em.total_renewable_curtailed_kwh,
            "operating_cost_cny": em.operating_cost_cny,
            "diesel_liters": record.fuel_summary.total_liters,
            "renewable_penetration_pct": em.renewable_penetration_pct,
            "renewable_utilization_pct": em.renewable_utilization_pct,
            "security_passed": record.security_report.passed,
            "security_violations": record.security_report.violations[:4],
            "coordination_linked": bool(cm.get("linked")),
            "coordination_soc_err_pct": cm.get("terminal_soc_err_pct", 0.0),
            "fuel_summary": {"total_liters": record.fuel_summary.total_liters},
            "energy_metrics": em.model_dump(mode="json"),
            "security_report": record.security_report.model_dump(mode="json"),
            "created_at": record.created_at,
        }

    def save_module_run(self, record: ModuleRunRecord) -> None:
        summary_str = json.dumps(self._build_run_summary_dict(record), ensure_ascii=False)
        with self._lock, self._connect() as connection:
            connection.execute(
                """INSERT OR REPLACE INTO module_runs(run_id,module,mode_id,status,total_liters,created_at,payload,summary_json)
                VALUES(?,?,?,?,?,?,?,?)""",
                (
                    record.run_id,
                    record.module.value,
                    record.mode_id,
                    record.status,
                    record.fuel_summary.total_liters,
                    record.created_at,
                    record.model_dump_json(),
                    summary_str,
                ),
            )
            self._write_dispatch_intervals(
                connection,
                plan_id=record.run_id,
                kind=record.module.value,
                mode_id=record.mode_id,
                interval_minutes=record.interval_minutes,
                dispatch_rows=record.dispatch,
                created_at=record.created_at,
            )
            connection.execute(
                """INSERT INTO module_control_state(module,auto_enabled,active_mode_id,last_executed_run_id,updated_at)
                VALUES(?,1,?,?,?)
                ON CONFLICT(module) DO UPDATE SET
                    active_mode_id=excluded.active_mode_id,
                    last_executed_run_id=excluded.last_executed_run_id,
                    updated_at=excluded.updated_at""",
                (record.module.value, record.mode_id, record.run_id, record.created_at),
            )
            # 滚动清理：每模块每模式仅保留最近 60 次历史运行，防止长期 7×24 运行数据库无限膨胀
            old_rows = connection.execute(
                """SELECT run_id FROM module_runs
                WHERE module=? AND mode_id=?
                ORDER BY created_at DESC LIMIT -1 OFFSET 60""",
                (record.module.value, record.mode_id),
            ).fetchall()
            if old_rows:
                old_ids = [(r["run_id"],) for r in old_rows]
                connection.executemany("DELETE FROM module_runs WHERE run_id=?", old_ids)
                connection.executemany("DELETE FROM schedule_dispatch_intervals WHERE plan_id=?", old_ids)
            connection.commit()

    def get_module_control(self, module: str) -> ModuleControlState:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT module,auto_enabled,active_mode_id,published_run_id,last_executed_run_id,updated_at FROM module_control_state WHERE module=?",
                (module,),
            ).fetchone()
            if row is None:
                return ModuleControlState(module=ModuleName(module), updated_at=_now())
            return ModuleControlState(
                module=ModuleName(row["module"]),
                auto_enabled=bool(row["auto_enabled"]),
                active_mode_id=row["active_mode_id"],
                published_run_id=row["published_run_id"],
                last_executed_run_id=row["last_executed_run_id"],
                updated_at=row["updated_at"],
            )

    def update_module_control(self, state: ModuleControlState) -> ModuleControlState:
        ts = _now()
        stored = state.model_copy(update={"updated_at": ts})
        with self._lock, self._connect() as connection:
            connection.execute(
                """INSERT OR REPLACE INTO module_control_state(module,auto_enabled,active_mode_id,published_run_id,last_executed_run_id,updated_at)
                VALUES(?,?,?,?,?,?)""",
                (
                    stored.module.value,
                    int(stored.auto_enabled),
                    stored.active_mode_id,
                    stored.published_run_id,
                    stored.last_executed_run_id,
                    ts,
                ),
            )
            connection.commit()
        return stored

    def get_module_run(self, run_id: str) -> ModuleRunRecord | None:
        """按主键 run_id 精确读取单条完整运行记录，避免批量反序列化多条大 payload。"""
        with self._connect() as connection:
            row = connection.execute("SELECT payload FROM module_runs WHERE run_id=?", (run_id,)).fetchone()
            return None if row is None else ModuleRunRecord.model_validate_json(row["payload"])

    def latest_module_run(self, module: str, mode_id: str | None = None) -> ModuleRunRecord | None:
        with self._connect() as connection:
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

    def latest_module_run_summary(self, module: str, mode_id: str | None = None) -> dict | None:
        """零 dispatch 反序列化读取最新运行轻量摘要，兼容历史旧行并自动回填 summary_json。"""
        with self._connect() as connection:
            if mode_id:
                row = connection.execute(
                    "SELECT run_id, summary_json FROM module_runs WHERE module=? AND mode_id=? ORDER BY created_at DESC LIMIT 1",
                    (module, mode_id),
                ).fetchone()
            else:
                row = connection.execute(
                    "SELECT run_id, summary_json FROM module_runs WHERE module=? ORDER BY created_at DESC LIMIT 1",
                    (module,),
                ).fetchone()
            if row is None:
                return None
            if row["summary_json"]:
                return json.loads(row["summary_json"])
            full_row = connection.execute(
                "SELECT payload FROM module_runs WHERE run_id=?", (row["run_id"],)
            ).fetchone()
            if full_row is None:
                return None
            rec = ModuleRunRecord.model_validate_json(full_row["payload"])
            summary = self._build_run_summary_dict(rec)
        with self._lock, self._connect() as wconn:
            wconn.execute(
                "UPDATE module_runs SET summary_json=? WHERE run_id=?",
                (json.dumps(summary, ensure_ascii=False), row["run_id"]),
            )
            wconn.commit()
        return summary

    def list_module_run_summaries(self, module: str, mode_id: str | None = None, limit: int = 30) -> list[dict]:
        """批量读取历史运行轻量摘要，免去传输与反序列化数 MB 逐时明细。"""
        with self._connect() as connection:
            if mode_id:
                rows = connection.execute(
                    "SELECT run_id, summary_json FROM module_runs WHERE module=? AND mode_id=? ORDER BY created_at DESC LIMIT ?",
                    (module, mode_id, limit),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT run_id, summary_json FROM module_runs WHERE module=? ORDER BY created_at DESC LIMIT ?",
                    (module, limit),
                ).fetchall()
            result: list[dict] = []
            backfills: list[tuple[str, str]] = []
            for row in rows:
                if row["summary_json"]:
                    result.append(json.loads(row["summary_json"]))
                else:
                    full_row = connection.execute(
                        "SELECT payload FROM module_runs WHERE run_id=?", (row["run_id"],)
                    ).fetchone()
                    if full_row is None:
                        continue
                    rec = ModuleRunRecord.model_validate_json(full_row["payload"])
                    summary = self._build_run_summary_dict(rec)
                    result.append(summary)
                    backfills.append((json.dumps(summary, ensure_ascii=False), row["run_id"]))
        if backfills:
            with self._lock, self._connect() as wconn:
                wconn.executemany("UPDATE module_runs SET summary_json=? WHERE run_id=?", backfills)
                wconn.commit()
        return result

    def list_module_runs(self, module: str, mode_id: str | None = None, limit: int = 30) -> list[ModuleRunRecord]:
        with self._connect() as connection:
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

    def subscribe_module_logs(self, module: str) -> queue.Queue[dict]:
        q: queue.Queue[dict] = queue.Queue(maxsize=256)
        with self._sub_lock:
            self._log_subscribers.append((module, q))
        return q

    def unsubscribe_module_logs(self, q: queue.Queue[dict]) -> None:
        with self._sub_lock:
            self._log_subscribers = [(m, item) for (m, item) in self._log_subscribers if item is not q]

    def add_module_log(self, entry: ModuleLogEntry) -> ModuleLogEntry:
        with self._lock, self._connect() as connection:
            cur = connection.execute(
                "INSERT INTO module_logs(module,mode_id,run_id,level,event,message,created_at) VALUES(?,?,?,?,?,?,?)",
                (entry.module.value, entry.mode_id, entry.run_id, entry.level, entry.event, entry.message, entry.created_at),
            )
            new_id = int(cur.lastrowid or 0)
            # 周期性滚动清理日志（每模块保留最近 2500 条），避免长期运行单表膨胀
            if new_id % 100 == 0:
                connection.execute(
                    """DELETE FROM module_logs WHERE module=? AND id NOT IN (
                        SELECT id FROM module_logs WHERE module=? ORDER BY id DESC LIMIT 2500
                    )""",
                    (entry.module.value, entry.module.value),
                )
            connection.commit()
        stored = entry.model_copy(update={"id": new_id})
        payload = stored.model_dump(mode="json")
        with self._sub_lock:
            for mod_key, q in list(self._log_subscribers):
                if mod_key in (stored.module.value, "*"):
                    try:
                        q.put_nowait(payload)
                    except queue.Full:
                        pass
        return stored

    def list_module_logs(
        self,
        module: str,
        mode_id: str | None = None,
        limit: int = 120,
        after_id: int | None = None,
    ) -> list[ModuleLogEntry]:
        with self._connect() as connection:
            if after_id is not None:
                if mode_id:
                    rows = connection.execute(
                        "SELECT id,module,mode_id,run_id,level,event,message,created_at FROM module_logs WHERE module=? AND mode_id=? AND id>? ORDER BY id ASC LIMIT ?",
                        (module, mode_id, int(after_id), limit),
                    ).fetchall()
                else:
                    rows = connection.execute(
                        "SELECT id,module,mode_id,run_id,level,event,message,created_at FROM module_logs WHERE module=? AND id>? ORDER BY id ASC LIMIT ?",
                        (module, int(after_id), limit),
                    ).fetchall()
            elif mode_id:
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
