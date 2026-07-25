from datetime import datetime

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.api.dependencies import workspace_id
from agent_core.db.session import get_db_session
from agent_core.models.base import Priority, TaskStatus
from agent_core.schemas.tasks import (
    TaskCreate,
    TaskHistoryRead,
    TaskProgressUpdate,
    TaskRead,
    TaskStatusUpdate,
    TaskTimeLog,
    TaskUpdate,
)
from agent_core.services.tasks import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])


def service(db: AsyncSession, workspace: str) -> TaskService:
    return TaskService(db, workspace)


@router.get("", response_model=list[TaskRead])
async def list_tasks(
    task_status: TaskStatus | None = None,
    plan_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    overdue: bool = False,
    priority: Priority | None = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).list(
        status=task_status,
        plan_id=plan_id,
        date_from=date_from,
        date_to=date_to,
        overdue=overdue,
        priority=priority,
        limit=limit,
    )


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    body: TaskCreate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).create(body)


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(
    task_id: str, db: AsyncSession = Depends(get_db_session), workspace: str = Depends(workspace_id)
):
    return await service(db, workspace).get(task_id)


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: str,
    body: TaskUpdate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).update(task_id, body)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: str, db: AsyncSession = Depends(get_db_session), workspace: str = Depends(workspace_id)
):
    await service(db, workspace).delete(task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{task_id}/status", response_model=TaskRead)
async def set_task_status(
    task_id: str,
    body: TaskStatusUpdate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).set_status(task_id, body)


@router.post("/{task_id}/progress", response_model=TaskRead)
async def set_task_progress(
    task_id: str,
    body: TaskProgressUpdate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).set_progress(task_id, body)


@router.post("/{task_id}/time-log", response_model=TaskRead)
async def log_task_time(
    task_id: str,
    body: TaskTimeLog,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).log_time(task_id, body)


@router.get("/{task_id}/history", response_model=list[TaskHistoryRead])
async def task_history(
    task_id: str, db: AsyncSession = Depends(get_db_session), workspace: str = Depends(workspace_id)
):
    return await service(db, workspace).history(task_id)
