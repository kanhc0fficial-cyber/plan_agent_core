from datetime import datetime

from pydantic import BaseModel, Field

from agent_core.models.base import SessionStatus
from agent_core.schemas.common import ORMModel


class SessionCreate(BaseModel):
    title: str | None = Field(default=None, max_length=300)
    channel: str = "app"


class SessionUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=300)
    status: SessionStatus | None = None
    summary: str | None = None


class SessionRead(ORMModel):
    id: str
    workspace_id: str
    title: str | None
    channel: str
    status: SessionStatus
    summary: str | None
    created_at: datetime
    updated_at: datetime
    last_message_at: datetime | None


class MessageRead(ORMModel):
    id: str
    session_id: str
    role: str
    content: str
    content_type: str
    channel: str
    created_at: datetime
