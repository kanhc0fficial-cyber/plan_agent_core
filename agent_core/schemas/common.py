from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ListResponse(BaseModel):
    items: list[Any]
    total: int


class StatusResponse(BaseModel):
    ok: bool = True


class ErrorResponse(BaseModel):
    detail: str


class TimeRangeQuery(BaseModel):
    date_from: datetime | None = None
    date_to: datetime | None = None


class PageParams(BaseModel):
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)
