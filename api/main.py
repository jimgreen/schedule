from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .routes import router


app = FastAPI(title="南极秦岭站高比例新能源微电网 MILP 调度平台", version="2.2.0")
app.include_router(router)
WEB_DIR = Path(__file__).resolve().parents[1] / "web"
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

VALID_SCREENS = {"home", "system", "weekly", "daily", "intraday"}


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
    """独立工程配置工作台（对齐 SCADA scdfe_d 风格）。"""
    console_path = WEB_DIR / "console" / "index.html"
    if not console_path.exists():
        return {"status": "ok", "message": "console assets have not been generated"}
    return FileResponse(console_path)
