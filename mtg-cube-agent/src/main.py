"""
FastAPI app entrypoint.
Serves API routes and static web UI.
Loads .env from the project root so OPENAI_API_KEY (and other vars) are available.
"""

from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root (parent of src/) so users can set OPENAI_API_KEY there
_load_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_load_env_path)

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.api.routes import router as api_router

app = FastAPI(
    title="Cubie",
    description="Cubie: analyze and design MTG cubes. "
    "AI suggestions (POST /api/analyze with include_suggestions=true) require OPENAI_API_KEY in the environment (users provide their own key).",
)

# API first so /api/* takes precedence
app.include_router(api_router, prefix="/api")

# Static files (Web UI)
static_dir = Path(__file__).resolve().parent.parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
