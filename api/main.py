from __future__ import annotations

import argparse
from contextlib import asynccontextmanager
from pathlib import Path
import sys
from typing import Sequence
from urllib.parse import quote

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import config as app_config
from fastapi import FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.routing import Route

from ai_assistant import router as ai_assistant_router
from common.manual_export import MANUAL_HTML_PATH, ensure_manual_pdf
from mcp_server import mcp as schedule_mcp
from mcp_server import mcp_streamable_http_endpoint
from api.routes import router


class SSEAwareGZipMiddleware:
    """对常规 API/页面启用 GZip 压缩，但对 SSE、AI 流式对话与 MCP Streamable HTTP 零缓冲直通，防止连接池卡死。"""

    def __init__(self, app, minimum_size: int = 1024):
        self.app = app
        self.gzip_app = GZipMiddleware(app, minimum_size=minimum_size)

    async def __call__(self, scope, receive, send):
        if scope.get("type") == "http":
            path = scope.get("path", "")
            headers = dict(scope.get("headers") or [])
            accept = headers.get(b"accept", b"").lower()
            if (
                path.endswith("/logs/stream")
                or path == "/api/ai/chat/stream"
                or (path.startswith("/api/ai/sessions/") and path.endswith("/approve"))
                or path in ("/mcp", "/mcp/", "/api/mcp", "/api/mcp/")
                or b"text/event-stream" in accept
            ):
                await self.app(scope, receive, send)
                return
        await self.gzip_app(scope, receive, send)


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    """托管 MCP Streamable HTTP 会话管理器生命周期，使 /mcp 与 /api/mcp 随主 Web 同步启停。"""
    async with mcp_streamable_http_endpoint.lifespan():
        yield


app = FastAPI(
    title="南极秦岭站高比例新能源微电网 MILP 调度平台",
    version="2.7.0",
    lifespan=_lifespan,
)
app.add_middleware(SSEAwareGZipMiddleware, minimum_size=1024)
app.include_router(router)
app.include_router(ai_assistant_router)
# 直接注册 Streamable HTTP MCP 路由（同时兼容 POST /mcp 与 POST /api/mcp，零 307 重定向）
app.router.routes.append(Route("/mcp", endpoint=mcp_streamable_http_endpoint, methods=["GET", "POST", "DELETE"]))
app.router.routes.append(Route("/api/mcp", endpoint=mcp_streamable_http_endpoint, methods=["GET", "POST", "DELETE"]))
WEB_DIR = Path(__file__).resolve().parents[1] / "web"
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

VALID_SCREENS = {"home", "system", "weekly", "daily", "intraday"}
VALID_MODULES = {"weekly", "daily", "intraday"}
VALID_SUBPAGES = {"input", "security", "run", "output", "logs"}


@app.get("/", include_in_schema=False)
def portal_home():
    """默认入口：SCADA 风格南极秦岭站统一门户主页面。"""
    portal_path = WEB_DIR / "portal" / "index.html"
    if not portal_path.exists():
        return {"status": "ok", "message": "portal assets have not been generated"}
    return FileResponse(portal_path)


@app.get("/screen", include_in_schema=False)
@app.get("/screen/{view}", include_in_schema=False)
def screen_view(view: str = "system"):
    """直达整站 / 周前 / 日前 / 日内大屏视图。"""
    if view not in VALID_SCREENS:
        raise HTTPException(status_code=404, detail=f"未知大屏视图: {view}")
    portal_path = WEB_DIR / "portal" / "index.html"
    if not portal_path.exists():
        return {"status": "ok", "message": "portal assets have not been generated"}
    return FileResponse(portal_path)


@app.get("/console", include_in_schema=False)
def engineering_console():
    """原独立配置台已去重并有机合入系统首页与三层模块子页，访问旧路径自动跳转首页。"""
    return RedirectResponse(url="/#home", status_code=307)


def _attachment_headers(filename: str) -> dict[str, str]:
    encoded = quote(filename)
    return {"Content-Disposition": f"attachment; filename=\"software_manual.{filename.rsplit('.', 1)[-1]}\"; filename*=UTF-8''{encoded}"}


@app.get("/manual", include_in_schema=False)
def software_manual_view():
    """在线阅读《南极秦岭站微电网调度平台 · 软件使用说明书》。"""
    if not MANUAL_HTML_PATH.exists():
        raise HTTPException(status_code=404, detail="软件说明书尚未生成，请运行 python scripts/build_manual.py")
    return FileResponse(MANUAL_HTML_PATH, media_type="text/html; charset=utf-8")


@app.get("/manual/download/html", include_in_schema=False)
def software_manual_download_html():
    """以单文件离线 HTML 附件形式下载软件说明书（内嵌全部实景截图与 SVG 架构图）。"""
    if not MANUAL_HTML_PATH.exists():
        raise HTTPException(status_code=404, detail="软件说明书 HTML 文件不存在")
    return FileResponse(
        MANUAL_HTML_PATH,
        media_type="text/html; charset=utf-8",
        headers=_attachment_headers("南极秦岭站微电网调度平台_软件说明书.html"),
    )


@app.get("/manual/download/pdf", include_in_schema=False)
def software_manual_download_pdf():
    """以高保真中文 A4 PDF 附件形式下载软件说明书。"""
    try:
        pdf_path = ensure_manual_pdf(force=False)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"PDF 说明书生成或读取失败: {exc}") from exc
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        headers=_attachment_headers("南极秦岭站微电网调度平台_软件说明书.pdf"),
    )


@app.get("/runtime-logs", include_in_schema=False)
def runtime_logs_viewer():
    """按天运行日志文件 (.log) 高密度人机界面。"""
    from fastapi.responses import HTMLResponse
    from common.runtime_log import render_runtime_log_viewer_html

    return HTMLResponse(
        render_runtime_log_viewer_html(
            module_title="Schedule 运行日志文件 (.log)",
            api_prefix="/api/runtime-logs",
            back_url="/",
        )
    )


@app.get("/{module}/{subpage}", include_in_schema=False)
def module_subpage(module: str, subpage: str):
    """周前 / 日前 / 日内 3 模块 × 4 子目录独立子页面（input/run/output/logs；security 自动跳转至 run）。"""
    if module not in VALID_MODULES or subpage not in VALID_SUBPAGES:
        raise HTTPException(status_code=404, detail=f"未知模块子页面: /{module}/{subpage}")
    if subpage == "security":
        return RedirectResponse(url=f"/{module}/run", status_code=307)
    page_path = WEB_DIR / module / subpage / "index.html"
    if not page_path.exists():
        raise HTTPException(status_code=404, detail=f"子页面文件缺失: {page_path}")
    return FileResponse(page_path)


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
    """构建 Web 调度平台命令行启动参数解析器（未指定项统一回退 config.py）。"""
    parser = argparse.ArgumentParser(description="南极秦岭站高比例新能源微电网 MILP 调度平台 Web 服务")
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
    """支持通过 --workspace / --runtime / --scene / --host / --port 指定配置并启动 Web 服务。"""
    import os
    import uvicorn

    raw_argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_arg_parser()
    args = parser.parse_args(raw_argv)
    app_config.apply_cli_config(args, service="web", sync_env=True)
    host, port = resolve_server_bind(args)

    # 避免 uvicorn --reload 在后台脱离模式下触发 reloader 子进程冲突
    explicit_daemon = bool(args.daemon) or os.environ.get("SCADA_DAEMON", "").strip().lower() in {"1", "true", "yes", "on"}
    if not args.reload or explicit_daemon:
        daemon_argv = [tok for tok in raw_argv if tok != "--reload"] if args.reload else raw_argv
        if args.reload and explicit_daemon:
            print("[提示] 后台脱离模式与 --reload 互斥，已自动关闭热重载后转入后台运行。", flush=True)
        display_host = "127.0.0.1" if host in {"0.0.0.0", "::", "[::]"} else host
        url_hint = f"http://{display_host}:{port}/" if port else f"http://{display_host}/"
        daemonized, _ = _maybe_daemonize(
            "schedule_web",
            module="api.main",
            argv=daemon_argv,
            cwd=_PROJECT_ROOT,
            log_dir=_PROJECT_ROOT / "logs",
            url_hint=url_hint,
        )
        if daemonized:
            return

    if args.reload:
        uvicorn.run("api.main:app", host=host, port=port, reload=True)
    else:
        uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
