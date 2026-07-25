from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.api.dependencies import workspace_id
from agent_core.db.session import get_db_session
from agent_core.models.base import ReminderStatus
from agent_core.schemas.reminders import ReminderCreate, ReminderRead, ReminderUpdate
from agent_core.services.reminders import ReminderService

router = APIRouter(prefix="/reminders", tags=["reminders"])


def service(db: AsyncSession, workspace: str) -> ReminderService:
    return ReminderService(db, workspace)


@router.get("", response_model=list[ReminderRead])
async def list_reminders(
    reminder_status: ReminderStatus | None = None,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).list(reminder_status)


@router.post("", response_model=ReminderRead, status_code=status.HTTP_201_CREATED)
async def create_reminder(
    body: ReminderCreate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).create(body)


@router.get("/{reminder_id}", response_model=ReminderRead)
async def get_reminder(
    reminder_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).get(reminder_id)


@router.patch("/{reminder_id}", response_model=ReminderRead)
async def update_reminder(
    reminder_id: str,
    body: ReminderUpdate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).update(reminder_id, body)


@router.delete("/{reminder_id}", response_model=ReminderRead)
async def cancel_reminder(
    reminder_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).cancel(reminder_id)


@router.post("/{reminder_id}/acknowledge", response_model=ReminderRead)
async def acknowledge_reminder(
    reminder_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).acknowledge(reminder_id)
