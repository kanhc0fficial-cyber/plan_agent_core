from __future__ import annotations

from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.base import Priority, TaskStatus
from agent_core.models.task import Task, TaskHistory
from agent_core.repositories.tasks import TaskRepository
from agent_core.schemas.tasks import (
    TaskCreate,
    TaskProgressUpdate,
    TaskStatusUpdate,
    TaskTimeLog,
    TaskUpdate,
)
from agent_core.services import NotFoundError


class TaskService:
    def __init__(self, session: AsyncSession, workspace_id: str):
        self.repo = TaskRepository(session)
        self.workspace_id = workspace_id

    async def list(
        self,
        *,
        status: TaskStatus | None = None,
        plan_id: str | None = None,
        priority: Priority | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        overdue: bool = False,
        limit: int = 100,
    ) -> list[Task]:
        return await self.repo.list_filtered(
            self.workspace_id,
            status=status,
            plan_id=plan_id,
            priority=priority,
            date_from=date_from,
            date_to=date_to,
            overdue=overdue,
            limit=limit,
        )

    async def get(self, task_id: str) -> Task:
        task = await self.repo.get(task_id, self.workspace_id)
        if task is None:
            raise NotFoundError("task not found")
        return task

    async def create(self, data: TaskCreate) -> Task:
        return await self.repo.create_with_history(self.workspace_id, data.model_dump())

    async def update(self, task_id: str, data: TaskUpdate) -> Task:
        return await self.repo.update_fields(
            await self.get(task_id), data.model_dump(exclude_unset=True), reason=None, source="user"
        )

    async def set_status(self, task_id: str, data: TaskStatusUpdate) -> Task:
        return await self.repo.set_status(
            await self.get(task_id), data.status, reason=data.reason, source=data.source
        )

    async def set_progress(self, task_id: str, data: TaskProgressUpdate) -> Task:
        return await self.repo.set_progress(
            await self.get(task_id), data.progress, reason=data.reason, source=data.source
        )

    async def log_time(self, task_id: str, data: TaskTimeLog) -> Task:
        return await self.repo.log_time(
            await self.get(task_id), data.minutes, reason=data.reason, source=data.source
        )

    async def history(self, task_id: str) -> list[TaskHistory]:
        await self.get(task_id)
        return await self.repo.history(task_id)

    async def delete(self, task_id: str) -> None:
        await self.repo.delete(await self.get(task_id))
