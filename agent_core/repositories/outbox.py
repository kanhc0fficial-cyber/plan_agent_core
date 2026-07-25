from datetime import UTC, datetime

from sqlalchemy import select, update

from agent_core.models.base import OutboxStatus
from agent_core.models.outbox_command import OutboxCommand
from agent_core.repositories.base import Repository


class OutboxRepository(Repository[OutboxCommand]):
    model = OutboxCommand

    async def pending(self, target: str | None = None, limit: int = 100) -> list[OutboxCommand]:
        now = datetime.now(UTC)
        query = select(OutboxCommand).where(
            OutboxCommand.status == OutboxStatus.PENDING, OutboxCommand.available_at <= now
        )
        if target:
            query = query.where(OutboxCommand.target == target)
        return list(
            await self.session.scalars(query.order_by(OutboxCommand.created_at).limit(limit))
        )

    async def claim(self, command_id: str) -> OutboxCommand | None:
        result = await self.session.execute(
            update(OutboxCommand)
            .where(
                OutboxCommand.id == command_id,
                OutboxCommand.status == OutboxStatus.PENDING,
            )
            .values(status=OutboxStatus.CLAIMED, sent_at=datetime.now(UTC))
        )
        if result.rowcount != 1:  # type: ignore[attr-defined]
            return None
        await self.session.flush()
        return await self.get(command_id)
