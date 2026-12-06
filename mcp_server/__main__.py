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
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    # 在延迟导入 server 与 api.routes 之前应用 workspace/runtime/scene/host/port 配置
    app_config.apply_cli_config(args, service="mcp", sync_env=True)
    host, port = resolve_mcp_bind(args)

    from mcp_server.server import mcp

    mcp.settings.host = host
    mcp.settings.port = port
    mcp.settings.streamable_http_path = args.path
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
