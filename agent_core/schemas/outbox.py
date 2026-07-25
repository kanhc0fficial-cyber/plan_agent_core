from datetime import datetime

from pydantic import BaseModel, Field

from agent_core.models.base import OutboxStatus
from agent_core.schemas.common import ORMModel


class OutboxCreate(BaseModel):
    command_type: str
    payload_json: dict = Field(default_factory=dict)
    target: str
    available_at: datetime | None = None


class OutboxComplete(BaseModel):
    result_json: dict = Field(default_factory=dict)


class OutboxFail(BaseModel):
    error_message: str


class OutboxRead(ORMModel):
    id: str
    command_type: str
    payload_json: dict
    target: str
    status: OutboxStatus
    created_at: datetime
    available_at: datetime
    sent_at: datetime | None
    completed_at: datetime | None
    result_json: dict | None
    error_message: str | None
    retry_count: int
