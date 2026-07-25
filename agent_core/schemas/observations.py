from datetime import datetime

from pydantic import BaseModel, Field

from agent_core.schemas.common import ORMModel


class ObservationCreate(BaseModel):
    observation_type: str = Field(min_length=1, max_length=80)
    source: str = "user"
    occurred_at: datetime | None = None
    value_json: dict = Field(default_factory=dict)
    summary: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    related_task_id: str | None = None
    related_plan_id: str | None = None


class ObservationRead(ORMModel):
    id: str
    workspace_id: str
    observation_type: str
    source: str
    occurred_at: datetime
    value_json: dict
    summary: str | None
    confidence: float | None
    related_task_id: str | None
    related_plan_id: str | None
    created_at: datetime


class ObservationSummary(BaseModel):
    count: int
    by_type: dict[str, int]
    recent_summaries: list[str]
