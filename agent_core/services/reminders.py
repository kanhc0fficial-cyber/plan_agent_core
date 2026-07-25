from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.base import JobStatus, ReminderStatus
from agent_core.models.reminder import Reminder
from agent_core.models.scheduled_job import ScheduledJob
from agent_core.repositories.jobs import JobRepository
from agent_core.repositories.reminders import ReminderRepository
from agent_core.schemas.reminders import ReminderCreate, ReminderUpdate
from agent_core.services import NotFoundError


class ReminderService:
    def __init__(self, session: AsyncSession, workspace_id: str):
        self.repo = ReminderRepository(session)
        self.jobs = JobRepository(session)
        self.workspace_id = workspace_id

    async def list(self, status: ReminderStatus | None = None) -> list[Reminder]:
        return await self.repo.list_filtered(self.workspace_id, status)

    async def get(self, reminder_id: str) -> Reminder:
        reminder = await self.repo.get(reminder_id, self.workspace_id)
        if reminder is None:
            raise NotFoundError("reminder not found")
        return reminder

    async def create(self, data: ReminderCreate) -> Reminder:
        reminder = await self.repo.create(workspace_id=self.workspace_id, **data.model_dump())
        await self.jobs.create(
            job_type="fire_reminder",
            payload_json={"reminder_id": reminder.id},
            run_at=reminder.trigger_at,
            repeat_rule=reminder.repeat_rule,
            status=JobStatus.PENDING,
            next_run_at=reminder.trigger_at,
        )
        return reminder

    async def update(self, reminder_id: str, data: ReminderUpdate) -> Reminder:
        reminder = await self.repo.update(
            await self.get(reminder_id), data.model_dump(exclude_unset=True)
        )
        if "trigger_at" in data.model_fields_set or "repeat_rule" in data.model_fields_set:
            jobs = await self.repo.session.scalars(
                select(ScheduledJob).where(
                    ScheduledJob.job_type == "fire_reminder",
                    ScheduledJob.status == JobStatus.PENDING,
                )
            )
            for job in jobs:
                if job.payload_json.get("reminder_id") == reminder.id:
                    job.run_at = reminder.trigger_at
                    job.next_run_at = reminder.trigger_at
                    job.repeat_rule = reminder.repeat_rule
        await self.repo.session.flush()
        return reminder

    async def cancel(self, reminder_id: str) -> Reminder:
        return await self.repo.update(
            await self.get(reminder_id), {"status": ReminderStatus.CANCELLED}
        )

    async def acknowledge(self, reminder_id: str) -> Reminder:
        return await self.repo.update(
            await self.get(reminder_id),
            {
                "status": ReminderStatus.ACKNOWLEDGED,
                "acknowledged_at": datetime.now(UTC),
            },
        )
