from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from agent_core.models.base import Priority, TaskStatus
from agent_core.schemas.common import ORMModel


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str | None = None
    plan_id: str | None = None
    parent_task_id: str | None = None
    status: TaskStatus = TaskStatus.INBOX
    priority: Priority = Priority.NORMAL
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    deadline: datetime | None = None
    estimated_minutes: int | None = Field(default=None, ge=0)
    progress: int = Field(default=0, ge=0, le=100)
    source: str = "user"

    @model_validator(mode="after")
    def validate_schedule(self) -> "TaskCreate":
        if (
            self.scheduled_start
            and self.scheduled_end
            and self.scheduled_end < self.scheduled_start
        ):
            raise ValueError("scheduled_end must not be before scheduled_start")
        return self


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = None
    plan_id: str | None = None
    parent_task_id: str | None = None
    priority: Priority | None = None
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    deadline: datetime | None = None
    estimated_minutes: int | None = Field(default=None, ge=0)


class TaskStatusUpdate(BaseModel):
    status: TaskStatus
    reason: str | None = None
    source: str = "user"


class TaskProgressUpdate(BaseModel):
    progress: int = Field(ge=0, le=100)
    reason: str | None = None
    source: str = "user"


class TaskTimeLog(BaseModel):
    minutes: int = Field(gt=0)
    reason: str | None = None
    source: str = "user"


class TaskRead(ORMModel):
    id: str
    workspace_id: str
    plan_id: str | None
    parent_task_id: str | None
    title: str
    description: str | None
    status: TaskStatus
    priority: Priority
    scheduled_start: datetime | None
    scheduled_end: datetime | None
    deadline: datetime | None
    estimated_minutes: int | None
    actual_minutes: int | None
    progress: int
    source: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None


class TaskHistoryRead(ORMModel):
    id: str
    task_id: str
    event_type: str
    old_value_json: dict | None
    new_value_json: dict | None
    reason: str | None
    source: str
    created_at: datetime
