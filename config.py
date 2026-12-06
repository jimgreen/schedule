"""调度平台全局配置模块：集中管理 workspace 与 scene 路径及运行时参数覆盖。

路径组织规范：
- 场景根目录：``{workspace}/{scene}``
- 数据库目录：``{workspace}/{scene}/sqldb``
  - 电网物理模型库：``sqldb/model/devices.db``
  - 新能源预测库：  ``sqldb/forecast/renewgen.db``
  - 负荷预测库：    ``sqldb/forecast/load.db``
  - 气象预测库：    ``sqldb/forecast/weather.db``
  - 调度计划主库：  ``sqldb/schedule/schedule.db``

优先级规则：
1. 入口程序命令行显式传入的 ``--workspace`` / ``--scene`` 或 ``configure(...)``；
2. 环境变量（``SCHEDULE_WORKSPACE`` / ``SCHEDULE_SCENE``，以及单库覆盖变量
   ``SCHEDULE_MODEL_DB`` / ``SCHEDULE_RENEWGEN_DB`` / ``SCHEDULE_LOAD_DB`` / ``SCHEDULE_WEATHER_DB`` / ``SCHEDULE_DB_PATH``）；
3. 本文件顶部 ``WORKSPACE`` 与 ``SCENE`` 默认配置值。
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import threading
from typing import Callable

# ==================== 默认基础配置（未通过命令行或环境变量指定时生效） ====================
WORKSPACE: str = r"D:\codex\workspace\realtime"
SCENE: str = "qinling"

# 环境变量名常量
ENV_WORKSPACE = "SCHEDULE_WORKSPACE"
ENV_SCENE = "SCHEDULE_SCENE"

ENV_MODEL_DB = "SCHEDULE_MODEL_DB"
ENV_RENEWGEN_DB = "SCHEDULE_RENEWGEN_DB"
ENV_LOAD_DB = "SCHEDULE_LOAD_DB"
ENV_WEATHER_DB = "SCHEDULE_WEATHER_DB"
ENV_SCHEDULE_DB = "SCHEDULE_DB_PATH"

# 运行时显式覆盖值（由入口程序命令行参数或 configure() 写入）
_LOCK = threading.RLock()
_RUNTIME_WORKSPACE: str | None = None
_RUNTIME_SCENE: str | None = None
_LISTENERS: list[Callable[[], None]] = []


def _clean_text(value: str | Path | None) -> str | None:
    """清理配置值，空白字符串视作未指定。"""
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def get_workspace() -> Path:
    """获取当前生效的 workspace 路径（显式指定 > 环境变量 > config.WORKSPACE）。"""
    with _LOCK:
        if _RUNTIME_WORKSPACE is not None:
            return Path(_RUNTIME_WORKSPACE)
    env_val = _clean_text(os.environ.get(ENV_WORKSPACE))
    if env_val is not None:
        return Path(env_val)
    return Path(WORKSPACE)


def get_scene() -> str:
    """获取当前生效的 scene 名称（显式指定 > 环境变量 > config.SCENE）。"""
    with _LOCK:
        if _RUNTIME_SCENE is not None:
            return _RUNTIME_SCENE
    env_val = _clean_text(os.environ.get(ENV_SCENE))
    if env_val is not None:
        return env_val
    return SCENE


def has_runtime_override() -> bool:
    """判断当前是否已通过命令行或 configure() 显式指定了 workspace 或 scene。"""
    with _LOCK:
        return _RUNTIME_WORKSPACE is not None or _RUNTIME_SCENE is not None


def get_scene_dir() -> Path:
    """获取当前场景根目录：{workspace}/{scene}。"""
    return get_workspace() / get_scene()


def get_sqldb_dir() -> Path:
    """获取当前场景 SQLite 数据库根目录：{workspace}/{scene}/sqldb。"""
    return get_scene_dir() / "sqldb"


def _resolve_db_path(env_key: str, *rel_parts: str) -> Path:
    """按优先级解析单个数据库路径。

    若入口显式指定了 workspace/scene，优先按新的 ``{workspace}/{scene}/sqldb/...`` 拼接；
    否则若设置了对应单库环境变量则优先使用环境变量，再回退到默认拼接路径。
    """
    if not has_runtime_override():
        env_db = _clean_text(os.environ.get(env_key))
        if env_db is not None:
            return Path(env_db)
    return get_sqldb_dir().joinpath(*rel_parts)


def get_model_db_path() -> Path:
    """获取电网物理模型库（devices.db）路径。"""
    return _resolve_db_path(ENV_MODEL_DB, "model", "devices.db")


def get_renewgen_db_path() -> Path:
    """获取新能源预测库（renewgen.db）路径。"""
    return _resolve_db_path(ENV_RENEWGEN_DB, "forecast", "renewgen.db")


def get_load_db_path() -> Path:
    """获取负荷预测库（load.db）路径。"""
    return _resolve_db_path(ENV_LOAD_DB, "forecast", "load.db")


def get_weather_db_path() -> Path:
    """获取气象预测库（weather.db）路径。"""
    return _resolve_db_path(ENV_WEATHER_DB, "forecast", "weather.db")


def get_schedule_db_path() -> Path:
    """获取调度计划主库（schedule.db）路径。"""
    return _resolve_db_path(ENV_SCHEDULE_DB, "schedule", "schedule.db")


def get_all_db_paths() -> dict[str, Path]:
    """返回全部 5 个核心数据库路径字典。"""
    return {
        "model": get_model_db_path(),
        "renewgen": get_renewgen_db_path(),
        "load": get_load_db_path(),
        "weather": get_weather_db_path(),
        "schedule": get_schedule_db_path(),
    }


def get_config_summary() -> dict[str, str]:
    """返回当前生效配置摘要（便于接口、日志与诊断输出）。"""
    dbs = get_all_db_paths()
    return {
        "workspace": str(get_workspace()),
        "scene": get_scene(),
        "scene_dir": str(get_scene_dir()),
        "sqldb_dir": str(get_sqldb_dir()),
        "model_db": str(dbs["model"]),
        "renewgen_db": str(dbs["renewgen"]),
        "load_db": str(dbs["load"]),
        "weather_db": str(dbs["weather"]),
        "schedule_db": str(dbs["schedule"]),
    }


def register_config_listener(callback: Callable[[], None]) -> None:
    """注册配置变更监听回调（如用于同步刷新模块内缓存的数据源实例）。"""
    with _LOCK:
        if callback not in _LISTENERS:
            _LISTENERS.append(callback)


def _notify_listeners() -> None:
    with _LOCK:
        callbacks = list(_LISTENERS)
    for cb in callbacks:
        cb()


def configure(
    workspace: str | Path | None = None,
    scene: str | None = None,
    *,
    sync_env: bool = False,
) -> dict[str, str]:
    """设置运行时 workspace / scene 覆盖值。

    未传入（为 ``None`` 或空白）的字段不覆盖默认回退行为，仍使用环境变量或 ``config.py`` 默认值。
    若 ``sync_env=True``，则将显式指定值同步写入当前进程环境变量，以便子进程（如 Uvicorn reload）继承。
    """
    global _RUNTIME_WORKSPACE, _RUNTIME_SCENE
    ws_clean = _clean_text(workspace)
    sc_clean = _clean_text(scene)
    with _LOCK:
        if ws_clean is not None:
            _RUNTIME_WORKSPACE = ws_clean
        if sc_clean is not None:
            _RUNTIME_SCENE = sc_clean
    if sync_env:
        if ws_clean is not None:
            os.environ[ENV_WORKSPACE] = ws_clean
        if sc_clean is not None:
            os.environ[ENV_SCENE] = sc_clean
    _notify_listeners()
    return get_config_summary()


def reset_runtime_config() -> dict[str, str]:
    """清除运行时显式覆盖值，恢复默认回退规则（主要用于测试隔离）。"""
    global _RUNTIME_WORKSPACE, _RUNTIME_SCENE
    with _LOCK:
        _RUNTIME_WORKSPACE = None
        _RUNTIME_SCENE = None
    _notify_listeners()
    return get_config_summary()


def add_workspace_scene_args(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """为入口程序的 ArgumentParser 统一注册 --workspace 与 --scene 参数。"""
    parser.add_argument(
        "--workspace",
        default=None,
        help=f"工作区根目录路径（未指定时默认使用 config.py 中的 WORKSPACE={WORKSPACE}）",
    )
    parser.add_argument(
        "--scene",
        default=None,
        help=f"场景名称（未指定时默认使用 config.py 中的 SCENE={SCENE}）",
    )
    return parser


def apply_cli_args(args: argparse.Namespace, *, sync_env: bool = True) -> dict[str, str]:
    """将解析后的 CLI 参数（workspace / scene）应用到全局运行时配置。"""
    ws = getattr(args, "workspace", None)
    sc = getattr(args, "scene", None)
    return configure(workspace=ws, scene=sc, sync_env=sync_env)
