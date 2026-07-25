from datetime import date, datetime

from pydantic import BaseModel, Field

from agent_core.models.base import PlanStatus, Priority
from agent_core.schemas.common import ORMModel


class PlanCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str | None = None
    status: PlanStatus = PlanStatus.DRAFT
    priority: Priority = Priority.NORMAL
    start_date: date | None = None
    target_date: date | None = None
    progress: int = Field(default=0, ge=0, le=100)


class PlanUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = None
    status: PlanStatus | None = None
    priority: Priority | None = None
    start_date: date | None = None
    target_date: date | None = None
    progress: int | None = Field(default=None, ge=0, le=100)


class PlanRead(ORMModel):
    id: str
    workspace_id: str
    title: str
    description: str | None
    status: PlanStatus
    priority: Priority
    start_date: date | None
    target_date: date | None
    progress: int
    created_at: datetime
    updated_at: datetime
