from datetime import datetime

from pydantic import BaseModel, Field


class DeviceEventCreate(BaseModel):
    event_id: str = Field(min_length=1, max_length=100)
    event_type: str = Field(min_length=1, max_length=80)
    occurred_at: datetime
    source: str = Field(min_length=1, max_length=80)
    payload: dict = Field(default_factory=dict)


class DeviceEventResult(BaseModel):
    ok: bool = True
    observation_id: str
    action: str
