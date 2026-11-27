from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .routes import router


app = FastAPI(title="南极秦岭站高比例新能源微电网 MILP 调度平台", version="2.1.0")
app.include_router(router)
WEB_DIR = Path(__file__).resolve().parents[1] / "web"
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

VALID_SCREENS = {"system", "weekly", "daily", "intraday"}


@app.get("/", include_in_schema=False)
def index():
    index_path = WEB_DIR / "index.html"
    if not index_path.exists():
        return {"status": "ok", "message": "web assets have not been generated"}
    return FileResponse(index_path)


@app.get("/screen", include_in_schema=False)
@app.get("/screen/{view}", include_in_schema=False)
def screen_view(view: str = "system"):
    if view not in VALID_SCREENS:
        raise HTTPException(status_code=404, detail=f"未知大屏视图: {view}")
    screen_path = WEB_DIR / "screen.html"
    if not screen_path.exists():
        return {"status": "ok", "message": "screen assets have not been generated"}
    return FileResponse(screen_path)
