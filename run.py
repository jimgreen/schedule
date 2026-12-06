"""调度平台根目录统一启动入口。

用法示例：
  python run.py                                                       # 使用 config.py 默认 WORKSPACE 与 SCENE
  python run.py --workspace D:\\codex\\workspace\\simulation --scene qinling
  python run.py --scene test_station --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import argparse
from typing import Sequence

import config as app_config


def build_arg_parser() -> argparse.ArgumentParser:
    """构建根目录启动入口的参数解析器。"""
    parser = argparse.ArgumentParser(description="南极秦岭站高比例新能源微电网 MILP 调度平台统一启动入口")
    app_config.add_workspace_scene_args(parser)
    parser.add_argument("--host", default="0.0.0.0", help="Web 服务监听主机（默认 0.0.0.0）")
    parser.add_argument("--port", type=int, default=8000, help="Web 服务监听端口（默认 8000）")
    parser.add_argument("--reload", action="store_true", help="是否启用 Uvicorn 开发热重载")
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    """先解析并生效 workspace/scene 配置，再加载应用并启动 Uvicorn。"""
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    # 在导入 api.main / api.routes 之前即生效配置，确保所有数据源直接绑定目标路径
    app_config.apply_cli_args(args, sync_env=True)

    import uvicorn

    if args.reload:
        uvicorn.run("api.main:app", host=args.host, port=args.port, reload=True)
    else:
        from api.main import app

        uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
