from common.coordination import initial_runtime_state
from common.sample_data import default_case
from common.store import ScheduleStore


def test_sqlite_store_round_trips_qinling_case_and_runtime_state(tmp_path):
    store = ScheduleStore(tmp_path / "schedule.db")
    case = default_case()
    store.save_case(case)
    loaded = store.load_case()
    assert loaded is not None
    assert loaded.station_name == case.station_name
    assert loaded.grid.islanded is True
    assert len(loaded.hydrogen_systems) == len(case.hydrogen_systems)
    assert loaded.hydrogen_systems[0].tank.capacity_kg == case.hydrogen_systems[0].tank.capacity_kg
    assert loaded.generators[0].fuel_curve[1].liters_per_hour == case.generators[0].fuel_curve[1].liters_per_hour

    rt = initial_runtime_state(case)
    rt.step_index = 12
    store.save_runtime_state(rt)
    loaded_rt = store.load_runtime_state()
    assert loaded_rt is not None
    assert loaded_rt.step_index == 12

    with store._connect() as connection:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {
        "diesel_generators",
        "fuel_curve_points",
        "hydrogen_systems",
        "security_configs",
        "runtime_state",
        "plans",
        "audit_events",
    }.issubset(tables)
