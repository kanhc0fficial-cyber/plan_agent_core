from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.api.dependencies import workspace_id
from agent_core.db.session import get_db_session
from agent_core.schemas.events import DeviceEventCreate, DeviceEventResult
from agent_core.services.events import EventService

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=DeviceEventResult, status_code=status.HTTP_201_CREATED)
async def submit_event(
    body: DeviceEventCreate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await EventService(db, workspace).handle(body)
