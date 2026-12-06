"""验证全局配置模块 config.py 及所有入口程序的 --workspace / --scene 参数行为。"""

from __future__ import annotations

from pathlib import Path

import pytest

import config as app_config
from api import routes as api_routes
from common import rtdb_adapter
from common.rtdb_adapter import ForecastDataSourceReader, GridModelReader
from common.store import ScheduleStore


@pytest.fixture(autouse=True)
def _restore_config_after_test(monkeypatch):
    """每条用例前后隔离环境变量与运行时配置，并在结束后恢复原状。"""
    for key in (
        app_config.ENV_WORKSPACE,
        app_config.ENV_SCENE,
        app_config.ENV_MODEL_DB,
        app_config.ENV_RENEWGEN_DB,
        app_config.ENV_LOAD_DB,
        app_config.ENV_WEATHER_DB,
        app_config.ENV_SCHEDULE_DB,
    ):
        monkeypatch.delenv(key, raising=False)
    app_config.reset_runtime_config()
    try:
        yield
    finally:
        app_config.reset_runtime_config()


def test_defaults_come_from_config_module():
    """未传入参数或环境变量时，严格使用 config.py 中的 WORKSPACE 与 SCENE。"""
    expected_root = Path(app_config.WORKSPACE) / app_config.SCENE / "sqldb"
    assert app_config.get_workspace() == Path(app_config.WORKSPACE)
    assert app_config.get_scene() == app_config.SCENE
    assert app_config.get_model_db_path() == expected_root / "model" / "devices.db"
    assert app_config.get_renewgen_db_path() == expected_root / "forecast" / "renewgen.db"
    assert app_config.get_load_db_path() == expected_root / "forecast" / "load.db"
    assert app_config.get_weather_db_path() == expected_root / "forecast" / "weather.db"
    assert app_config.get_schedule_db_path() == expected_root / "schedule" / "schedule.db"


def test_partial_override_falls_back_to_config_defaults(tmp_path, monkeypatch):
    """只指定 workspace 或只指定 scene 时，未指定项回退使用 config.py 配置值。"""
    default_ws = tmp_path / "default_ws"
    monkeypatch.setattr(app_config, "WORKSPACE", str(default_ws))

    custom_ws = tmp_path / "ws_a"
    app_config.configure(workspace=custom_ws, scene=None)
    assert app_config.get_workspace() == custom_ws
    assert app_config.get_scene() == app_config.SCENE
    assert app_config.get_schedule_db_path() == custom_ws / app_config.SCENE / "sqldb" / "schedule" / "schedule.db"

    app_config.reset_runtime_config()
    app_config.configure(workspace=None, scene="changcheng")
    assert app_config.get_workspace() == default_ws
    assert app_config.get_scene() == "changcheng"
    assert app_config.get_model_db_path() == default_ws / "changcheng" / "sqldb" / "model" / "devices.db"


def test_cli_override_takes_precedence_over_env_and_updates_datasources(tmp_path, monkeypatch):
    """命令行显式指定的 workspace/scene 优先于环境变量与默认值，且实时刷新所有数据源。"""
    env_ws = tmp_path / "env_ws"
    cli_ws = tmp_path / "cli_ws"
    monkeypatch.setenv(app_config.ENV_WORKSPACE, str(env_ws))
    monkeypatch.setenv(app_config.ENV_SCENE, "env_scene")
    assert app_config.get_workspace() == env_ws
    assert app_config.get_scene() == "env_scene"

    app_config.configure(workspace=cli_ws, scene="demo_site")
    expected_sqldb = cli_ws / "demo_site" / "sqldb"

    assert app_config.get_workspace() == cli_ws
    assert app_config.get_scene() == "demo_site"
    assert rtdb_adapter.DEFAULT_MODEL_DB == expected_sqldb / "model" / "devices.db"
    assert rtdb_adapter.DEFAULT_RENEWGEN_DB == expected_sqldb / "forecast" / "renewgen.db"
    assert rtdb_adapter.DEFAULT_LOAD_DB == expected_sqldb / "forecast" / "load.db"
    assert rtdb_adapter.DEFAULT_WEATHER_DB == expected_sqldb / "forecast" / "weather.db"
    assert rtdb_adapter.DEFAULT_SCHEDULE_DB == expected_sqldb / "schedule" / "schedule.db"

    # 新建数据层对象与 api.routes 全局数据源均自动指向新目录
    assert ScheduleStore().db_path == expected_sqldb / "schedule" / "schedule.db"
    assert GridModelReader().model_db == expected_sqldb / "model" / "devices.db"
    fr = ForecastDataSourceReader()
    assert fr.renewgen_db == expected_sqldb / "forecast" / "renewgen.db"
    assert fr.load_db == expected_sqldb / "forecast" / "load.db"
    assert fr.weather_db == expected_sqldb / "forecast" / "weather.db"

    assert api_routes.store.db_path == expected_sqldb / "schedule" / "schedule.db"
    assert api_routes.model_reader.model_db == expected_sqldb / "model" / "devices.db"
    assert api_routes.forecast_reader.load_db == expected_sqldb / "forecast" / "load.db"

    status = api_routes.datasources_status()
    assert status["workspace"] == str(cli_ws)
    assert status["scene"] == "demo_site"


def test_all_entrypoints_accept_workspace_and_scene_args(tmp_path, monkeypatch):
    """校验所有入口程序均支持 --workspace 与 --scene 并在缺省时回退 config.py。"""
    import run as root_run
    from api import main as api_main
    from mcp_server import __main__ as mcp_main
    from scripts import build_manual, capture_ai_manual_shots, capture_tutorial_shots

    default_ws = tmp_path / "default_entry_ws"
    monkeypatch.setattr(app_config, "WORKSPACE", str(default_ws))

    entrypoints = [
        root_run.build_arg_parser,
        api_main.build_arg_parser,
        mcp_main.build_arg_parser,
        build_manual.build_arg_parser,
        capture_ai_manual_shots.build_arg_parser,
        capture_tutorial_shots.build_arg_parser,
    ]
    ws_dir = str(tmp_path / "entry_ws")

    for build_parser in entrypoints:
        # 1. 不传参数 -> 解析结果为 None，apply 后使用 config.py 默认值
        app_config.reset_runtime_config()
        args_default = build_parser().parse_args([])
        assert args_default.workspace is None
        assert args_default.scene is None
        app_config.apply_cli_args(args_default, sync_env=False)
        assert app_config.get_workspace() == default_ws
        assert app_config.get_scene() == app_config.SCENE

        # 2. 传 --workspace 与 --scene -> 生效指定值
        app_config.reset_runtime_config()
        args_custom = build_parser().parse_args(["--workspace", ws_dir, "--scene", "taishan"])
        app_config.apply_cli_args(args_custom, sync_env=False)
        assert app_config.get_workspace() == Path(ws_dir)
        assert app_config.get_scene() == "taishan"

        # 3. 仅传 --scene -> workspace 回退使用 config.WORKSPACE
        app_config.reset_runtime_config()
        args_scene_only = build_parser().parse_args(["--scene", "kunlun"])
        app_config.apply_cli_args(args_scene_only, sync_env=False)
        assert app_config.get_workspace() == default_ws
        assert app_config.get_scene() == "kunlun"
