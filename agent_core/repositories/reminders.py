from datetime import datetime

from sqlalchemy import select

from agent_core.models.base import ReminderStatus
from agent_core.models.reminder import Reminder
from agent_core.repositories.base import Repository


class ReminderRepository(Repository[Reminder]):
    model = Reminder

    async def list_filtered(
        self, workspace_id: str, status: ReminderStatus | None = None, limit: int = 100
    ) -> list[Reminder]:
        query = select(Reminder).where(Reminder.workspace_id == workspace_id)
        if status:
            query = query.where(Reminder.status == status)
        return list(await self.session.scalars(query.order_by(Reminder.trigger_at).limit(limit)))

    async def due(self, now: datetime, limit: int = 100) -> list[Reminder]:
        return list(
            await self.session.scalars(
                select(Reminder)
                .where(Reminder.status == ReminderStatus.SCHEDULED, Reminder.trigger_at <= now)
                .order_by(Reminder.trigger_at)
                .limit(limit)
            )
        )
