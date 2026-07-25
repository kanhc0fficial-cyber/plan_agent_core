from datetime import datetime

from sqlalchemy import select

from agent_core.models.base import JobStatus
from agent_core.models.scheduled_job import ScheduledJob
from agent_core.repositories.base import Repository


class JobRepository(Repository[ScheduledJob]):
    model = ScheduledJob

    async def due(self, now: datetime, limit: int = 100) -> list[ScheduledJob]:
        return list(
            await self.session.scalars(
                select(ScheduledJob)
                .where(
                    ScheduledJob.status == JobStatus.PENDING,
                    ScheduledJob.next_run_at <= now,
                )
                .order_by(ScheduledJob.next_run_at)
                .limit(limit)
            )
        )
