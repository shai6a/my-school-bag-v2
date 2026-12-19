"""FastAPI entry point: API + serves the built PWA."""
from __future__ import annotations
import logging
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .dates import default_target_date, now_il
from .service import get_day

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
app = FastAPI(title="My School Bag – התיק שלי")
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@app.get("/api/health")
async def health():
    return {"ok": True, "now": now_il().isoformat(timespec="seconds"),
            "default_target": default_target_date().isoformat(), "source": config.SCHOOL_URL}


@app.get("/api/day")
async def day(date_: str | None = Query(None, alias="date"), refresh: bool = False):
    try:
        target = date.fromisoformat(date_) if date_ else None
    except ValueError:
        raise HTTPException(400, "date must be YYYY-MM-DD")
    data = await get_day(target, refresh=refresh)
    return JSONResponse(data, headers={"Cache-Control": "no-store"})


if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    async def spa(path: str):
        f = DIST / path
        if path and f.is_file():
            return FileResponse(f, headers={"Cache-Control": "no-cache"})
        return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
