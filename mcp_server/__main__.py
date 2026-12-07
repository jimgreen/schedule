"""南极秦岭站微电网 MILP 调度平台 MCP 服务命令行启动入口。

默认采用 Streamable HTTP 协议（监听 /mcp），主机与端口默认读取 config.py（HOST / PORTS["mcp"]），同时兼容 stdio 与 sse：
  python -m mcp_server                                                       # 使用 config.py 默认配置 (HOST:PORTS["mcp"]/mcp)
  python -m mcp_server --workspace D:\\codex\\workspace --runtime realtime --scene qinling
  python -m mcp_server --transport streamable-http --port 8001               # 显式覆盖端口
  python -m mcp_server --transport stdio                                     # 本地桌面 AI 客户端 stdio 拉起
  python -m mcp_server --transport sse --port 8001                           # 兼容旧版 SSE 客户端
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Sequence

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import config as app_config


def _maybe_daemonize(
    service_name: str,
    *,
    module: str,
    argv: Sequence[str],
    cwd: Path,
    log_dir: Path,
    url_hint: str = "",
) -> tuple[bool, list[str]]:
    """优先调用上级公共 web_daemon.py，缺失时平滑回退到前台运行。"""
    import importlib.util

    for candidate in (_PROJECT_ROOT.parent / "web_daemon.py", _PROJECT_ROOT / "web_daemon.py"):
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
                    module=module,
                    argv=argv,
                    cwd=cwd,
                    log_dir=log_dir,
                    url_hint=url_hint,
                )
    cleaned = [tok for tok in argv if tok not in {"--daemon", "--background", "--foreground"}]
    return False, cleaned


def build_arg_parser() -> argparse.ArgumentParser:
    """构建 MCP Server 启动参数解析器（未指定项统一回退 config.py）。"""
    parser = argparse.ArgumentParser(description="南极秦岭站微电网 MILP 调度平台 MCP Server")
    app_config.add_config_arguments(parser, service="mcp", include_server=True)
    parser.add_argument(
        "--transport",
        choices=("streamable-http", "stdio", "sse"),
        default="streamable-http",
        help="MCP 传输协议（默认 streamable-http）",
    )
    parser.add_argument("--path", default="/mcp", help="Streamable HTTP 挂载路径（默认 /mcp）")
    parser.add_argument("--daemon", "--background", dest="daemon", action="store_true", help="仅 HTTP/SSE 网络传输模式有效：强制转入后台脱离终端运行")
    parser.add_argument("--foreground", dest="foreground", action="store_true", help="强制留在前台运行（便于控制台调试）")
    return parser


def resolve_mcp_bind(args: argparse.Namespace) -> tuple[str, int]:
    """解析 MCP 服务监听地址与端口（默认取 config.HOST 与 config.PORTS['mcp']，保留 port=0 兼容）。"""
    host = app_config.get_host(args.host)
    if args.port == 0 and not isinstance(args.port, bool):
        port = 0
    else:
        port = app_config.get_port("mcp", override=args.port)
    return host, port


def main(argv: Sequence[str] | None = None) -> None:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_arg_parser()
    args = parser.parse_args(raw_argv)
    # 在延迟导入 server 与 api.routes 之前应用 workspace/scene/runtime/host/port 配置
    app_config.apply_cli_config(args, service="mcp", sync_env=True)
    host, port = resolve_mcp_bind(args)

    # 仅 HTTP/SSE 网络传输模式允许转后台，stdio 模式严禁脱离控制台
    if args.transport != "stdio":
        display_host = "127.0.0.1" if host in {"0.0.0.0", "::", "[::]"} else host
        url_hint = f"http://{display_host}:{port}{args.path}" if port else f"http://{display_host}{args.path}"
        daemonized, _ = _maybe_daemonize(
            "schedule_mcp",
            module="mcp_server",
            argv=raw_argv,
            cwd=_PROJECT_ROOT,
            log_dir=_PROJECT_ROOT / "logs",
            url_hint=url_hint,
        )
        if daemonized:
            return

    from mcp_server.server import mcp

    mcp.settings.host = host
    mcp.settings.port = port
    mcp.settings.streamable_http_path = args.path
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
