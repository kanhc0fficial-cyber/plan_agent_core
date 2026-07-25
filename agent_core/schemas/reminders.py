from datetime import datetime

from pydantic import BaseModel, Field

from agent_core.models.base import ReminderStatus
from agent_core.schemas.common import ORMModel


class ReminderCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    message: str = Field(min_length=1)
    trigger_at: datetime
    level: int = Field(default=1, ge=1, le=5)
    task_id: str | None = None
    plan_id: str | None = None
    repeat_rule: str | None = Field(default=None, pattern=r"^(daily|weekly)?$")
    created_by: str = "user"


class ReminderUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    message: str | None = Field(default=None, min_length=1)
    trigger_at: datetime | None = None
    level: int | None = Field(default=None, ge=1, le=5)
    repeat_rule: str | None = Field(default=None, pattern=r"^(daily|weekly)?$")
    status: ReminderStatus | None = None


class ReminderRead(ORMModel):
    id: str
    workspace_id: str
    task_id: str | None
    plan_id: str | None
    title: str
    message: str
    trigger_at: datetime
    level: int
    status: ReminderStatus
    repeat_rule: str | None
    created_by: str
    created_at: datetime
    updated_at: datetime
    fired_at: datetime | None
    acknowledged_at: datetime | None
