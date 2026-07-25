import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.agent.cancellation import cancellation_registry
from agent_core.agent.model_client import (
    ModelNotConfiguredError,
    OpenAICompatibleModelClient,
)
from agent_core.agent.runtime import AgentRuntime, RunCancelledError
from agent_core.api.dependencies import workspace_id
from agent_core.config import Settings, get_settings
from agent_core.db.session import get_db_session
from agent_core.models.base import RunStatus
from agent_core.repositories.runs import RunRepository
from agent_core.schemas.agent import AgentTurnRequest, AgentTurnResponse
from agent_core.services import NotFoundError

router = APIRouter(prefix="/agent", tags=["agent"])


def runtime(db: AsyncSession, workspace: str, settings: Settings) -> AgentRuntime:
    return AgentRuntime(db, workspace, settings, OpenAICompatibleModelClient(settings))


@router.post("/turn", response_model=AgentTurnResponse)
async def agent_turn(
    body: AgentTurnRequest,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
    settings: Settings = Depends(get_settings),
):
    if not settings.llm_api_key:
        raise HTTPException(status_code=503, detail="LLM_API_KEY is not configured")
    try:
        return await runtime(db, workspace, settings).run_turn(body)
    except ModelNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except RunCancelledError as exc:
        raise HTTPException(status_code=409, detail="run cancelled") from exc


@router.post("/turn/stream")
async def agent_turn_stream(
    body: AgentTurnRequest,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
    settings: Settings = Depends(get_settings),
):
    if not settings.llm_api_key:
        raise HTTPException(status_code=503, detail="LLM_API_KEY is not configured")

    async def events():
        queue: asyncio.Queue[dict | None] = asyncio.Queue()

        async def emit(event: dict) -> None:
            await queue.put(event)

        async def work() -> None:
            try:
                await runtime(db, workspace, settings).run_turn(body, emit)
                await db.commit()
            except Exception as exc:
                await db.rollback()
                if not isinstance(exc, RunCancelledError):
                    await emit({"type": "error", "code": "runtime_error", "message": str(exc)})
            finally:
                await queue.put(None)

        task = asyncio.create_task(work())
        try:
            while True:
                event = await queue.get()
                if event is None:
                    break
                yield json.dumps(event, ensure_ascii=False) + "\n"
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(events(), media_type="application/x-ndjson")


@router.post("/runs/{run_id}/cancel")
async def cancel_run(run_id: str, db: AsyncSession = Depends(get_db_session)):
    run_repo = RunRepository(db)
    run = await run_repo.get(run_id)
    if run is None:
        raise NotFoundError("agent run not found")
    signalled = await cancellation_registry.cancel(run_id)
    if not signalled and run.status == RunStatus.RUNNING:
        await run_repo.cancel(run)
    return {"ok": True, "run_id": run_id, "status": "cancelled"}
