"""调度平台根目录统一启动入口。

用法示例：
  python run.py                                                       # 使用 config.py 默认 WORKSPACE/RUNTIME/SCENE/HOST/PORT
  python run.py --workspace D:\\codex\\workspace --runtime simulation --scene qinling
  python run.py --scene test_station --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import argparse
import importlib.util
import os
from pathlib import Path
import sys
from typing import Sequence

import config as app_config

ROOT = Path(__file__).resolve().parent


def _env_truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def _maybe_daemonize(
    service_name: str,
    *,
    script: Path,
    argv: Sequence[str],
    cwd: Path,
    log_dir: Path,
    url_hint: str = "",
) -> tuple[bool, list[str]]:
    """优先调用上级公共 web_daemon.py，缺失时平滑回退到前台运行。"""
    for candidate in (ROOT.parent / "web_daemon.py", ROOT / "web_daemon.py"):
        if candidate.is_file():
            mod_key = "_codex_web_daemon"
            mod = sys.modules.get(mod_key)
            cached = getattr(mod, "__file__", None) if mod is not None else None
            if mod is None or not cached or Path(cached).resolve() != candidate.resolve():
                spec = importlib.util.spec_from_file_location(mod_key, candidate)
                if spec is not None and spec.loader is not None:
                    loaded = importlib.util.module_from_spec(spec)
                    sys.modules[mod_key] = loaded
                    spec.loader.exec_module(loaded)
                    mod = loaded
            fn = getattr(mod, "maybe_daemonize", None)
            if callable(fn):
                return fn(
                    service_name,
                    script=script,
                    argv=argv,
                    cwd=cwd,
                    log_dir=log_dir,
                    url_hint=url_hint,
                )
    cleaned = [tok for tok in argv if tok not in {"--daemon", "--background", "--foreground"}]
    return False, cleaned


def build_arg_parser() -> argparse.ArgumentParser:
    """构建根目录启动入口的参数解析器（未指定项统一回退 config.py）。"""
    parser = argparse.ArgumentParser(description="南极秦岭站高比例新能源微电网 MILP 调度平台统一启动入口")
    app_config.add_config_arguments(parser, service="web", include_server=True)
    parser.add_argument("--reload", action="store_true", help="是否启用 Uvicorn 开发热重载（前台模式）")
    parser.add_argument("--daemon", "--background", dest="daemon", action="store_true", help="强制转入后台脱离终端运行（关闭窗口不退出）")
    parser.add_argument("--foreground", dest="foreground", action="store_true", help="强制留在前台运行（便于控制台调试）")
    return parser


def resolve_server_bind(args: argparse.Namespace) -> tuple[str, int]:
    """解析 Web 服务监听地址与端口（保留 port=0 随机空闲端口兼容）。"""
    host = app_config.get_host(args.host)
    if args.port == 0 and not isinstance(args.port, bool):
        port = 0
    else:
        port = app_config.get_port("web", override=args.port)
    return host, port


def main(argv: Sequence[str] | None = None) -> None:
    """先解析并生效 workspace/runtime/scene/host/port 配置，再加载应用并启动 Uvicorn。"""
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_arg_parser()
    args = parser.parse_args(raw_argv)
    # 在导入 api.main / api.routes 之前即生效配置，确保所有数据源直接绑定目标路径
    app_config.apply_cli_config(args, service="web", sync_env=True)
    host, port = resolve_server_bind(args)

    # 避免 uvicorn --reload 在后台脱离模式下触发 reloader 子进程冲突：
    # 1) 仅传 --reload 且未显式要求后台时保留在前台热重载；
    # 2) 同时显式要求后台与 --reload 时自动剥离 --reload 再转入后台运行。
    explicit_daemon = bool(args.daemon) or _env_truthy("SCADA_DAEMON")
    if not args.reload or explicit_daemon:
        daemon_argv = [tok for tok in raw_argv if tok != "--reload"] if args.reload else raw_argv
        if args.reload and explicit_daemon:
            print("[提示] 后台脱离模式与 --reload 互斥，已自动关闭热重载后转入后台运行。", flush=True)
        display_host = "127.0.0.1" if host in {"0.0.0.0", "::", "[::]"} else host
        url_hint = f"http://{display_host}:{port}/" if port else f"http://{display_host}/"
        daemonized, _ = _maybe_daemonize(
            "schedule_web",
            script=Path(__file__).resolve(),
            argv=daemon_argv,
            cwd=ROOT,
            log_dir=ROOT / "logs",
            url_hint=url_hint,
        )
        if daemonized:
            return

    import uvicorn

    if args.reload:
        uvicorn.run("api.main:app", host=host, port=port, reload=True)
    else:
        from api.main import app

        uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
