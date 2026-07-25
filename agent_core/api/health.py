from fastapi import APIRouter, Request

from agent_core.config import get_settings
from agent_core.db.engine import database_is_healthy

router = APIRouter(tags=["system"])


@router.get("/health")
async def health(request: Request) -> dict:
    settings = get_settings()
    database_ok = await database_is_healthy()
    return {
        "ok": database_ok,
        "database": "ok" if database_ok else "error",
        "model_configured": bool(settings.llm_api_key),
        "scheduler_running": bool(getattr(request.app.state, "scheduler_running", False)),
    }
