from datetime import datetime

from pydantic import BaseModel, Field

from agent_core.models.base import NoteType, RecordStatus
from agent_core.schemas.common import ORMModel


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    body_markdown: str = ""
    note_type: NoteType = NoteType.OTHER
    tags_json: list[str] = Field(default_factory=list)
    source: str = "user"


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    body_markdown: str | None = None
    note_type: NoteType | None = None
    tags_json: list[str] | None = None
    status: RecordStatus | None = None


class NoteRead(ORMModel):
    id: str
    workspace_id: str
    title: str
    body_markdown: str
    note_type: NoteType
    tags_json: list[str]
    status: RecordStatus
    source: str
    created_at: datetime
    updated_at: datetime


class NoteSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=50)


class MarkdownImportRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    markdown: str
    note_type: NoteType = NoteType.REFERENCE
    tags: list[str] = Field(default_factory=list)
