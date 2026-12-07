"""验证全局配置模块 config.py 及所有入口程序的 workspace / runtime / scene / host / port 参数行为。"""

from __future__ import annotations

import os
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
        f"{app_config.ENV_PREFIX}_WORKSPACE_ROOT",
        app_config.ENV_RUNTIME,
        f"{app_config.ENV_PREFIX}_RUNTIME_NAME",
        app_config.ENV_SCENE,
        f"{app_config.ENV_PREFIX}_SCENE_NAME",
        f"{app_config.ENV_PREFIX}_HOST",
        f"{app_config.ENV_PREFIX}_PORT",
        f"{app_config.ENV_PREFIX}_WEB_PORT",
        f"{app_config.ENV_PREFIX}_MCP_PORT",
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
    """未传入参数或环境变量时，严格使用 config.py 中的 WORKSPACE / RUNTIME / SCENE / HOST / PORTS。"""
    expected_ws = Path(os.path.abspath(app_config.PROJECT_ROOT / app_config.WORKSPACE))
    expected_root = expected_ws / app_config.RUNTIME / app_config.SCENE / "sqldb"
    assert app_config.get_workspace() == expected_ws
    assert app_config.get_runtime() == app_config.RUNTIME
    assert app_config.get_scene() == app_config.SCENE
    assert app_config.get_host() == app_config.HOST
    assert app_config.get_port() == app_config.PORT
    assert app_config.get_port("web") == app_config.PORTS["web"]
    assert app_config.get_port("mcp") == app_config.PORTS["mcp"]
    assert app_config.get_ports() == dict(app_config.PORTS)
    assert app_config.get_model_db_path() == expected_root / "model" / "devices.db"
    assert app_config.get_renewgen_db_path() == expected_root / "forecast" / "renewgen.db"
    assert app_config.get_load_db_path() == expected_root / "forecast" / "load.db"
    assert app_config.get_weather_db_path() == expected_root / "forecast" / "weather.db"
    assert app_config.get_schedule_db_path() == expected_root / "schedule" / "schedule.db"


def test_dynamic_getters_reflect_module_constants_and_env_without_configure(tmp_path, monkeypatch):
    """未通过 configure() 锁定覆盖时，所有 getter 必须动态读取最新常量与环境变量而非旧缓存。"""
    dyn_ws = tmp_path / "dyn_ws"
    monkeypatch.setattr(app_config, "WORKSPACE", str(dyn_ws))
    monkeypatch.setattr(app_config, "RUNTIME", "simulation")
    monkeypatch.setattr(app_config, "SCENE", "taishan")
    monkeypatch.setattr(app_config, "HOST", "127.0.0.1")
    monkeypatch.setattr(app_config, "PORT", 8100)
    monkeypatch.setattr(app_config, "PORTS", {"web": 8100, "mcp": 8101})

    assert app_config.get_workspace() == dyn_ws
    assert app_config.get_runtime() == "simulation"
    assert app_config.get_scene() == "taishan"
    assert app_config.get_host() == "127.0.0.1"
    assert app_config.get_port() == 8100
    assert app_config.get_port("web") == 8100
    assert app_config.get_port("mcp") == 8101
    assert app_config.get_ports() == {"web": 8100, "mcp": 8101}
    assert app_config.get_scene_dir() == dyn_ws / "simulation" / "taishan"
    assert app_config.get_scene_dir(scene="kunlun") == dyn_ws / "simulation" / "kunlun"

    # 环境变量实时生效（无需重新调用 configure）
    monkeypatch.setenv("SCHEDULE_HOST", "192.168.10.5")
    monkeypatch.setenv("SCHEDULE_WEB_PORT", "8200")
    monkeypatch.setenv("SCHEDULE_MCP_PORT", "8201")
    assert app_config.get_host() == "192.168.10.5"
    assert app_config.get_port("web") == 8200
    assert app_config.get_port("mcp") == 8201
    assert app_config.get_ports() == {"web": 8200, "mcp": 8201}


def test_partial_override_falls_back_to_config_defaults(tmp_path, monkeypatch):
    """只指定 workspace 或只指定 scene 时，未指定项回退使用 config.py 配置值。"""
    default_ws = tmp_path / "default_ws"
    monkeypatch.setattr(app_config, "WORKSPACE", str(default_ws))

    custom_ws = tmp_path / "ws_a"
    app_config.configure(workspace=custom_ws, scene=None)
    assert app_config.get_workspace() == custom_ws
    assert app_config.get_runtime() == app_config.RUNTIME
    assert app_config.get_scene() == app_config.SCENE
    assert app_config.get_schedule_db_path() == (
        custom_ws / app_config.RUNTIME / app_config.SCENE / "sqldb" / "schedule" / "schedule.db"
    )

    app_config.reset_runtime_config()
    app_config.configure(workspace=None, scene="changcheng")
    assert app_config.get_workspace() == default_ws
    assert app_config.get_scene() == "changcheng"
    assert app_config.get_model_db_path() == (
        default_ws / app_config.RUNTIME / "changcheng" / "sqldb" / "model" / "devices.db"
    )


def test_cli_override_takes_precedence_over_env_and_updates_datasources(tmp_path, monkeypatch):
    """命令行显式指定的 workspace/runtime/scene 优先于环境变量与默认值，且实时刷新所有数据源。"""
    env_ws = tmp_path / "env_ws"
    cli_ws = tmp_path / "cli_ws"
    monkeypatch.setenv(app_config.ENV_WORKSPACE, str(env_ws))
    monkeypatch.setenv(app_config.ENV_RUNTIME, "env_rt")
    monkeypatch.setenv(app_config.ENV_SCENE, "env_scene")
    assert app_config.get_workspace() == env_ws
    assert app_config.get_runtime() == "env_rt"
    assert app_config.get_scene() == "env_scene"

    app_config.configure(workspace=cli_ws, runtime="simulation", scene="demo_site")
    expected_sqldb = cli_ws / "simulation" / "demo_site" / "sqldb"

    assert app_config.get_workspace() == cli_ws
    assert app_config.get_runtime() == "simulation"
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
    assert status["runtime"] == "simulation"
    assert status["scene"] == "demo_site"


def test_all_entrypoints_accept_workspace_scene_host_port_and_port_zero(tmp_path, monkeypatch):
    """校验所有入口均从 config.py 动态取值、支持 CLI 覆盖并保留 port=0 随机空闲端口兼容。"""
    import run as root_run
    from api import main as api_main
    from mcp_server import __main__ as mcp_main
    from scripts import build_manual, capture_ai_manual_shots, capture_tutorial_shots

    default_ws = tmp_path / "default_entry_ws"
    monkeypatch.setattr(app_config, "WORKSPACE", str(default_ws))
    monkeypatch.setattr(app_config, "RUNTIME", "realtime")
    monkeypatch.setattr(app_config, "HOST", "127.0.0.1")
    monkeypatch.setattr(app_config, "PORT", 8300)
    monkeypatch.setattr(app_config, "PORTS", {"web": 8300, "mcp": 8301})

    entrypoints = [
        (root_run.build_arg_parser, "web"),
        (api_main.build_arg_parser, "web"),
        (mcp_main.build_arg_parser, "mcp"),
        (build_manual.build_arg_parser, "web"),
        (capture_ai_manual_shots.build_arg_parser, "web"),
        (capture_tutorial_shots.build_arg_parser, "web"),
    ]
    ws_dir = str(tmp_path / "entry_ws")

    for build_parser, svc in entrypoints:
        # 1. 不传参数 -> 解析结果全为 None，apply 后使用 config.py 最新值
        app_config.reset_runtime_config()
        args_default = build_parser().parse_args([])
        assert args_default.workspace is None
        assert args_default.runtime is None
        assert args_default.scene is None
        assert args_default.host is None
        assert args_default.port is None
        app_config.apply_cli_config(args_default, service=svc, sync_env=False)
        assert app_config.get_workspace() == default_ws
        assert app_config.get_runtime() == "realtime"
        assert app_config.get_scene() == app_config.SCENE
        assert app_config.get_host() == "127.0.0.1"
        assert app_config.get_port(svc) == (8301 if svc == "mcp" else 8300)

        # 2. 传 --workspace / --runtime / --scene / --host / --port -> 生效指定值
        app_config.reset_runtime_config()
        args_custom = build_parser().parse_args([
            "--workspace", ws_dir,
            "--runtime", "simulation",
            "--scene", "taishan",
            "--host", "10.0.0.2",
            "--port", "9090",
        ])
        app_config.apply_cli_config(args_custom, service=svc, sync_env=False)
        assert app_config.get_workspace() == Path(ws_dir)
        assert app_config.get_runtime() == "simulation"
        assert app_config.get_scene() == "taishan"
        assert app_config.get_host() == "10.0.0.2"
        assert app_config.get_port(svc) == 9090

        # 3. 仅传 --scene -> workspace 回退使用 config.WORKSPACE
        app_config.reset_runtime_config()
        args_scene_only = build_parser().parse_args(["--scene", "kunlun"])
        app_config.apply_cli_config(args_scene_only, service=svc, sync_env=False)
        assert app_config.get_workspace() == default_ws
        assert app_config.get_scene() == "kunlun"

        # 4. 显式传入 --port 0 不得抛 ValueError
        app_config.reset_runtime_config()
        args_zero = build_parser().parse_args(["--port", "0"])
        app_config.apply_cli_config(args_zero, service=svc, sync_env=False)
        assert args_zero.port == 0

    # 校验服务绑定解析：未传参用 config.py，显式 port=0 原样保留 0
    app_config.reset_runtime_config()
    assert root_run.resolve_server_bind(root_run.build_arg_parser().parse_args([])) == ("127.0.0.1", 8300)
    assert root_run.resolve_server_bind(root_run.build_arg_parser().parse_args(["--port", "0"])) == ("127.0.0.1", 0)
    assert api_main.resolve_server_bind(api_main.build_arg_parser().parse_args([])) == ("127.0.0.1", 8300)
    assert api_main.resolve_server_bind(api_main.build_arg_parser().parse_args(["--port", "0"])) == ("127.0.0.1", 0)
    assert mcp_main.resolve_mcp_bind(mcp_main.build_arg_parser().parse_args([])) == ("127.0.0.1", 8301)
    assert mcp_main.resolve_mcp_bind(mcp_main.build_arg_parser().parse_args(["--port", "0"])) == ("127.0.0.1", 0)

    # 校验截图脚本默认 BASE URL 动态解析（通配 0.0.0.0 自动转为 127.0.0.1）
    monkeypatch.setattr(app_config, "HOST", "0.0.0.0")
    assert capture_ai_manual_shots.resolve_base_url() == "http://127.0.0.1:8300"
    assert capture_tutorial_shots.resolve_base_url() == "http://127.0.0.1:8300"
    assert capture_ai_manual_shots.resolve_base_url("http://10.1.2.3:8888/") == "http://10.1.2.3:8888"
    assert capture_tutorial_shots.resolve_base_url(host="10.1.2.3", port=8888) == "http://10.1.2.3:8888"


def test_web_daemon_reload_guard_and_stdio_mcp_never_daemonize(monkeypatch):
    """验证 schedule Web 入口后台脱离、--reload 防冲突处理，以及 stdio MCP 绝不转后台。"""
    from unittest.mock import MagicMock
    import run as root_run
    from api import main as api_main
    from mcp_server import __main__ as mcp_main
    import uvicorn

    # 1. run.py --daemon 正常触发 _maybe_daemonize 并提前返回
    mock_run_daemon = MagicMock(return_value=(True, []))
    mock_uv_run = MagicMock()
    monkeypatch.setattr(root_run, "_maybe_daemonize", mock_run_daemon)
    monkeypatch.setattr(uvicorn, "run", mock_uv_run)
    root_run.main(["--daemon"])
    mock_run_daemon.assert_called_once()
    mock_uv_run.assert_not_called()

    # 2. run.py --reload（无 --daemon）留在前台热重载，不自动转后台
    mock_run_daemon.reset_mock()
    monkeypatch.delenv("SCADA_DAEMON", raising=False)
    root_run.main(["--reload"])
    mock_run_daemon.assert_not_called()
    mock_uv_run.assert_called_once()
    assert mock_uv_run.call_args.kwargs.get("reload") is True

    # 3. run.py --daemon --reload 传给 _maybe_daemonize 时自动剥离 --reload，防止后台冲突
    mock_run_daemon.reset_mock()
    mock_uv_run.reset_mock()
    root_run.main(["--daemon", "--reload", "--port", "8123"])
    mock_run_daemon.assert_called_once()
    assert "--reload" not in list(mock_run_daemon.call_args.kwargs["argv"])
    mock_uv_run.assert_not_called()

    # 4. api/main.py --daemon 正常触发 _maybe_daemonize
    mock_api_daemon = MagicMock(return_value=(True, []))
    monkeypatch.setattr(api_main, "_maybe_daemonize", mock_api_daemon)
    api_main.main(["--daemon"])
    mock_api_daemon.assert_called_once()

    # 5. mcp_server --transport stdio 严禁调用 _maybe_daemonize
    import mcp_server.server as mcp_srv_mod
    mock_mcp_daemon = MagicMock(return_value=(True, []))
    mock_mcp_run = MagicMock()
    monkeypatch.setattr(mcp_main, "_maybe_daemonize", mock_mcp_daemon)
    monkeypatch.setattr(mcp_srv_mod.mcp, "run", mock_mcp_run)
    mcp_main.main(["--transport", "stdio", "--daemon"])
    mock_mcp_daemon.assert_not_called()
    mock_mcp_run.assert_called_once_with(transport="stdio")

    # 6. mcp_server --transport streamable-http 允许转后台
    mcp_main.main(["--transport", "streamable-http", "--daemon"])
    mock_mcp_daemon.assert_called_once()
