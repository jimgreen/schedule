"""南极秦岭站微电网 MILP 调度平台 MCP 服务命令行启动入口。

默认采用 Streamable HTTP 协议（监听 /mcp），同时兼容 stdio 与 sse：
  python -m mcp_server                                                       # 使用 config.py 默认配置 (127.0.0.1:8001/mcp)
  python -m mcp_server --workspace D:\\codex\\workspace\\realtime --scene qinling
  python -m mcp_server --transport streamable-http --port 8001               # 指定端口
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
    """构建 MCP Server 启动参数解析器。"""
    parser = argparse.ArgumentParser(description="南极秦岭站微电网 MILP 调度平台 MCP Server")
    app_config.add_workspace_scene_args(parser)
    parser.add_argument(
        "--transport",
        choices=("streamable-http", "stdio", "sse"),
        default="streamable-http",
        help="MCP 传输协议（默认 streamable-http）",
    )
    parser.add_argument("--host", default="127.0.0.1", help="HTTP/SSE 绑定主机（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8001, help="HTTP/SSE 监听端口（默认 8001）")
    parser.add_argument("--path", default="/mcp", help="Streamable HTTP 挂载路径（默认 /mcp）")
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    # 在延迟导入 server 与 api.routes 之前应用 workspace/scene 配置
    app_config.apply_cli_args(args, sync_env=True)

    from mcp_server.server import mcp

    mcp.settings.host = args.host
    mcp.settings.port = args.port
    mcp.settings.streamable_http_path = args.path
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
