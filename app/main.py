"""FastAPI application entry point.

Run with:  uvicorn app.main:app --reload     (or: python run.py)
"""
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import router
from app.core.config import APP_NAME, APP_VERSION

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

FRONTEND_DIR = Path(__file__).resolve().parent / "Frontend"

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description="Tell OWNSTYLE about yourself and get outfit recommendations from an LLM.",
)

app.include_router(router, prefix="/api")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")
