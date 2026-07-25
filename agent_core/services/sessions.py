from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.base import SessionStatus
from agent_core.models.session import Message, Session
from agent_core.repositories.sessions import SessionRepository
from agent_core.schemas.sessions import SessionCreate, SessionUpdate
from agent_core.services import NotFoundError


class SessionService:
    def __init__(self, db: AsyncSession, workspace_id: str):
        self.repo = SessionRepository(db)
        self.workspace_id = workspace_id

    async def list(self) -> list[Session]:
        return await self.repo.list(self.workspace_id, limit=100)

    async def get(self, session_id: str) -> Session:
        session = await self.repo.get(session_id, self.workspace_id)
        if session is None:
            raise NotFoundError("session not found")
        return session

    async def get_or_create(self, session_id: str | None, channel: str) -> Session:
        if session_id:
            return await self.get(session_id)
        return await self.repo.create(workspace_id=self.workspace_id, channel=channel)

    async def create(self, data: SessionCreate) -> Session:
        return await self.repo.create(workspace_id=self.workspace_id, **data.model_dump())

    async def update(self, session_id: str, data: SessionUpdate) -> Session:
        return await self.repo.update(
            await self.get(session_id), data.model_dump(exclude_unset=True)
        )

    async def close(self, session_id: str) -> Session:
        return await self.repo.update(await self.get(session_id), {"status": SessionStatus.CLOSED})

    async def messages(self, session_id: str, limit: int = 100) -> list[Message]:
        await self.get(session_id)
        return await self.repo.messages(session_id, limit)

    async def add_message(
        self, session: Session, role: str, content: str, channel: str, content_type: str = "text"
    ) -> Message:
        return await self.repo.add_message(session, role, content, content_type, channel)
