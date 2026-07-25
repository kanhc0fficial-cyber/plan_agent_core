from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.base import OutboxStatus
from agent_core.models.outbox_command import OutboxCommand
from agent_core.repositories.outbox import OutboxRepository
from agent_core.schemas.outbox import OutboxCreate
from agent_core.services import ConflictError, NotFoundError


class OutboxService:
    def __init__(self, session: AsyncSession):
        self.repo = OutboxRepository(session)

    async def create(self, data: OutboxCreate) -> OutboxCommand:
        values = data.model_dump()
        values["available_at"] = values["available_at"] or datetime.now(UTC)
        return await self.repo.create(**values)

    async def pending(self, target: str | None = None, limit: int = 100) -> list[OutboxCommand]:
        return await self.repo.pending(target, limit)

    async def get(self, command_id: str) -> OutboxCommand:
        command = await self.repo.get(command_id)
        if command is None:
            raise NotFoundError("outbox command not found")
        return command

    async def claim(self, command_id: str) -> OutboxCommand:
        command = await self.repo.claim(command_id)
        if command is None:
            raise ConflictError("command is no longer pending")
        return command

    async def complete(self, command_id: str, result: dict) -> OutboxCommand:
        command = await self.get(command_id)
        if command.status not in {OutboxStatus.CLAIMED, OutboxStatus.SENT}:
            raise ConflictError("only claimed or sent commands can complete")
        return await self.repo.update(
            command,
            {
                "status": OutboxStatus.COMPLETED,
                "completed_at": datetime.now(UTC),
                "result_json": result,
            },
        )

    async def fail(self, command_id: str, error: str) -> OutboxCommand:
        command = await self.get(command_id)
        if command.status not in {OutboxStatus.CLAIMED, OutboxStatus.SENT}:
            raise ConflictError("only claimed or sent commands can fail")
        return await self.repo.update(
            command,
            {
                "status": OutboxStatus.FAILED,
                "completed_at": datetime.now(UTC),
                "error_message": error,
                "retry_count": command.retry_count + 1,
            },
        )
