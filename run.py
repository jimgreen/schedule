"""调度平台根目录统一启动入口。

用法示例：
  python run.py                                                       # 使用 config.py 默认 WORKSPACE/RUNTIME/SCENE/HOST/PORT
  python run.py --workspace D:\\codex\\workspace --runtime simulation --scene qinling
  python run.py --scene test_station --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import argparse
from typing import Sequence

import config as app_config


def build_arg_parser() -> argparse.ArgumentParser:
    """构建根目录启动入口的参数解析器（未指定项统一回退 config.py）。"""
    parser = argparse.ArgumentParser(description="南极秦岭站高比例新能源微电网 MILP 调度平台统一启动入口")
    app_config.add_config_arguments(parser, service="web", include_server=True)
    parser.add_argument("--reload", action="store_true", help="是否启用 Uvicorn 开发热重载")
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
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    # 在导入 api.main / api.routes 之前即生效配置，确保所有数据源直接绑定目标路径
    app_config.apply_cli_config(args, service="web", sync_env=True)
    host, port = resolve_server_bind(args)

    import uvicorn

    if args.reload:
        uvicorn.run("api.main:app", host=host, port=port, reload=True)
    else:
        from api.main import app

        uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
