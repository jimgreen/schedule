"""南极秦岭站微电网 MILP 调度平台 MCP 服务命令行启动入口。

默认采用 Streamable HTTP 协议（监听 /mcp），同时兼容 stdio 与 sse：
  python -m mcp_server                                              # Streamable HTTP (127.0.0.1:8001/mcp)
  python -m mcp_server --transport streamable-http --port 8001      # 指定端口
  python -m mcp_server --transport stdio                            # 本地桌面 AI 客户端 stdio 拉起
  python -m mcp_server --transport sse --port 8001                  # 兼容旧版 SSE 客户端
"""

from __future__ import annotations

import argparse

from .server import mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="南极秦岭站微电网 MILP 调度平台 MCP Server")
    parser.add_argument(
        "--transport",
        choices=("streamable-http", "stdio", "sse"),
        default="streamable-http",
        help="MCP 传输协议（默认 streamable-http）",
    )
    parser.add_argument("--host", default="127.0.0.1", help="HTTP/SSE 绑定主机（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8001, help="HTTP/SSE 监听端口（默认 8001）")
    parser.add_argument("--path", default="/mcp", help="Streamable HTTP 挂载路径（默认 /mcp）")
    args = parser.parse_args()

    mcp.settings.host = args.host
    mcp.settings.port = args.port
    mcp.settings.streamable_http_path = args.path
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
