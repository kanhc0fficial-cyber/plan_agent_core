from datetime import UTC, datetime

from sqlalchemy import select

from agent_core.models.session import Message, Session
from agent_core.repositories.base import Repository


class SessionRepository(Repository[Session]):
    model = Session

    async def add_message(
        self, session: Session, role: str, content: str, content_type: str, channel: str
    ) -> Message:
        message = Message(
            session_id=session.id,
            role=role,
            content=content,
            content_type=content_type,
            channel=channel,
        )
        session.last_message_at = datetime.now(UTC)
        self.session.add(message)
        await self.session.flush()
        await self.session.refresh(message)
        return message

    async def messages(self, session_id: str, limit: int = 100) -> list[Message]:
        query = (
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = list(await self.session.scalars(query))
        return list(reversed(messages))
