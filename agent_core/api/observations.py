from datetime import datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.api.dependencies import workspace_id
from agent_core.db.session import get_db_session
from agent_core.schemas.observations import ObservationCreate, ObservationRead, ObservationSummary
from agent_core.services.observations import ObservationService

router = APIRouter(prefix="/observations", tags=["observations"])


@router.get("", response_model=list[ObservationRead])
async def list_observations(
    observation_type: str | None = None,
    since: datetime | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await ObservationService(db, workspace).list(observation_type, since, limit)


@router.post("", response_model=ObservationRead, status_code=status.HTTP_201_CREATED)
async def create_observation(
    body: ObservationCreate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await ObservationService(db, workspace).create(body)


@router.get("/summary", response_model=ObservationSummary)
async def observation_summary(
    limit: int = 100,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await ObservationService(db, workspace).summary(limit)
