from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from agent_core.models.base import Priority, TaskStatus
from agent_core.models.task import Task, TaskHistory
from agent_core.repositories.base import Repository

FINAL_TASK_STATUSES = {TaskStatus.COMPLETED, TaskStatus.SKIPPED, TaskStatus.CANCELLED}


class TaskRepository(Repository[Task]):
    model = Task

    async def create_with_history(self, workspace_id: str, values: dict[str, Any]) -> Task:
        task = await self.create(workspace_id=workspace_id, **values)
        self.session.add(
            TaskHistory(
                task_id=task.id,
                event_type="task_created",
                old_value_json=None,
                new_value_json={"title": task.title, "status": str(task.status)},
                source=task.source,
            )
        )
        await self.session.flush()
        return task

    async def list_filtered(
        self,
        workspace_id: str,
        *,
        status: TaskStatus | None = None,
        plan_id: str | None = None,
        priority: Priority | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        overdue: bool = False,
        limit: int = 100,
    ) -> list[Task]:
        query = select(Task).where(Task.workspace_id == workspace_id)
        if status is not None:
            query = query.where(Task.status == status)
        if plan_id is not None:
            query = query.where(Task.plan_id == plan_id)
        if priority is not None:
            query = query.where(Task.priority == priority)
        if date_from is not None:
            query = query.where(Task.scheduled_start >= date_from)
        if date_to is not None:
            query = query.where(Task.scheduled_start <= date_to)
        if overdue:
            query = query.where(
                Task.deadline < datetime.now(UTC), Task.status.not_in(FINAL_TASK_STATUSES)
            )
        query = query.order_by(
            Task.deadline.is_(None), Task.deadline, Task.created_at.desc()
        ).limit(limit)
        return list(await self.session.scalars(query))

    async def update_fields(
        self, task: Task, values: dict[str, Any], *, reason: str | None, source: str
    ) -> Task:
        old_values = {key: _json_value(getattr(task, key)) for key in values}
        updated = await self.update(task, values)
        event_type = (
            "rescheduled" if any(key.startswith("scheduled_") for key in values) else "updated"
        )
        self.session.add(
            TaskHistory(
                task_id=task.id,
                event_type=event_type,
                old_value_json=old_values,
                new_value_json={key: _json_value(value) for key, value in values.items()},
                reason=reason,
                source=source,
            )
        )
        await self.session.flush()
        return updated

    async def set_status(
        self, task: Task, status: TaskStatus, *, reason: str | None, source: str
    ) -> Task:
        old_status = task.status
        task.status = status
        event_type = "status_changed"
        if status == TaskStatus.COMPLETED:
            task.completed_at = datetime.now(UTC)
            task.progress = 100
            event_type = "completed"
        elif old_status == TaskStatus.COMPLETED:
            task.completed_at = None
            event_type = "reopened"
        elif status == TaskStatus.SKIPPED:
            event_type = "skipped"
        self.session.add(
            TaskHistory(
                task_id=task.id,
                event_type=event_type,
                old_value_json={"status": str(old_status)},
                new_value_json={"status": str(status)},
                reason=reason,
                source=source,
            )
        )
        await self.session.flush()
        await self.session.refresh(task)
        return task

    async def set_progress(
        self, task: Task, progress: int, *, reason: str | None, source: str
    ) -> Task:
        old_progress = task.progress
        task.progress = progress
        self.session.add(
            TaskHistory(
                task_id=task.id,
                event_type="progress_updated",
                old_value_json={"progress": old_progress},
                new_value_json={"progress": progress},
                reason=reason,
                source=source,
            )
        )
        await self.session.flush()
        await self.session.refresh(task)
        return task

    async def log_time(self, task: Task, minutes: int, *, reason: str | None, source: str) -> Task:
        previous = task.actual_minutes or 0
        task.actual_minutes = previous + minutes
        self.session.add(
            TaskHistory(
                task_id=task.id,
                event_type="time_logged",
                old_value_json={"actual_minutes": previous},
                new_value_json={"actual_minutes": task.actual_minutes, "added_minutes": minutes},
                reason=reason,
                source=source,
            )
        )
        await self.session.flush()
        await self.session.refresh(task)
        return task

    async def history(self, task_id: str) -> list[TaskHistory]:
        return list(
            await self.session.scalars(
                select(TaskHistory)
                .where(TaskHistory.task_id == task_id)
                .order_by(TaskHistory.created_at)
            )
        )


def _json_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value) if hasattr(value, "value") else value
