# main_new.py — Slim app entry point: init, CORS, static mounts, routers
#
# HOW TO SWITCH OVER:
#   1. Rename the current main.py  →  main_old.py  (backup)
#   2. Rename this file            →  main.py
#   3. Restart uvicorn as normal

from dotenv import load_dotenv
load_dotenv()

import os
import sys
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from database import init_db
from municipal_locations import MUNICIPAL_LOCATIONS

# ---------------------------------------------------------------------------
# AI module path — ensure the repo root is on sys.path so
# `from ai.civic_intelligence import ...` works in every sub-module.
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from ai.civic_intelligence import get_nearby_municipal_locations

# ---------------------------------------------------------------------------
# Import routers
# ---------------------------------------------------------------------------
from auth import router as auth_router
from reports import router as reports_router
from intelligence import router as intelligence_router
from messaging import router as messaging_router
from analytics import router as analytics_router
from vision import router as vision_router

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------
init_db()

app = FastAPI(title="Voice of the People", version="1.0.0")

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:8003",
        "http://localhost:8003",
        "http://0.0.0.0:8003",
    ],
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1|0\.0\.0\.0)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Global exception handler
# ---------------------------------------------------------------------------
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": str(exc.errors())},
    )

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(auth_router)
app.include_router(reports_router)
app.include_router(intelligence_router)
app.include_router(messaging_router)
app.include_router(analytics_router)
app.include_router(vision_router)

# ---------------------------------------------------------------------------
# Misc routes (not part of any sub-router)
# ---------------------------------------------------------------------------
@app.get("/")
@app.get("/index.html")
def home():
    """Serve the landing page (index.html) directly."""
    from fastapi.responses import FileResponse
    return FileResponse(os.path.join(ROOT_DIR, "index.html"))


@app.get("/municipalities/nearby")
def get_nearby_municipalities(lat: float, long: float, limit: int = 3):
    print(f"DEBUG: Nearby municipalities requested for {lat}, {long}")
    result = get_nearby_municipal_locations(lat, long, MUNICIPAL_LOCATIONS, limit=limit)
    print(f"DEBUG: Found {len(result)} municipalities: {result}")
    return result


@app.get("/municipalities/corporations")
def get_all_corporations():
    return [
        loc for loc in MUNICIPAL_LOCATIONS
        if str(loc.get("type", "")).lower() == "corporation"
    ]

# ---------------------------------------------------------------------------
# Static file mounts
# NOTE: Static mounts must come AFTER all route definitions so APIRouter
# routes are not shadowed by the catch-all StaticFiles handler.
# ---------------------------------------------------------------------------
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads",            StaticFiles(directory="uploads"),                                                       name="uploads")
app.mount("/userreports",         StaticFiles(directory=os.path.join(ROOT_DIR, "userreports"),         html=True),        name="userreports")
app.mount("/municipal_dashboard", StaticFiles(directory=os.path.join(ROOT_DIR, "municipal_dashboard"), html=True),        name="municipal_dashboard")
app.mount("/worker_app",          StaticFiles(directory=os.path.join(ROOT_DIR, "worker_app"),          html=True),        name="worker_app")
app.mount("/admin",               StaticFiles(directory=os.path.join(ROOT_DIR, "admin"),               html=True),        name="admin")
app.mount("/js",                  StaticFiles(directory=os.path.join(ROOT_DIR, "js")),                                    name="js")
if os.path.exists(os.path.join(ROOT_DIR, "css")):
    app.mount("/css",             StaticFiles(directory=os.path.join(ROOT_DIR, "css")),                                   name="css")

# ---------------------------------------------------------------------------
# Dev server entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
