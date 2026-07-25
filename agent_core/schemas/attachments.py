from datetime import datetime

from agent_core.models.base import ProcessingStatus
from agent_core.schemas.common import ORMModel


class AttachmentRead(ORMModel):
    id: str
    workspace_id: str
    file_name: str
    mime_type: str
    size_bytes: int
    sha256: str
    processing_status: ProcessingStatus
    extracted_text: str | None
    description: str | None
    related_note_id: str | None
    related_task_id: str | None
    created_at: datetime
    updated_at: datetime
