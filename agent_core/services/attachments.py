from __future__ import annotations

import hashlib
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.attachments.processor import DefaultAttachmentProcessor
from agent_core.attachments.storage import AttachmentStorage
from agent_core.config import Settings
from agent_core.models.attachment import Attachment
from agent_core.models.base import ProcessingStatus, new_uuid
from agent_core.repositories.attachments import AttachmentRepository
from agent_core.services import NotFoundError

ALLOWED_SUFFIXES = {".txt", ".md", ".pdf", ".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_MIME_TYPES = {
    "text/plain",
    "text/markdown",
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
}


class AttachmentService:
    def __init__(self, db: AsyncSession, workspace_id: str, settings: Settings):
        self.db = db
        self.workspace_id = workspace_id
        self.settings = settings
        self.repo = AttachmentRepository(db)
        self.storage = AttachmentStorage(settings.data_dir / "attachments")
        self.processor = DefaultAttachmentProcessor()

    async def create(
        self,
        file_name: str,
        mime_type: str,
        content: bytes,
        *,
        description: str | None = None,
        related_note_id: str | None = None,
        related_task_id: str | None = None,
    ) -> Attachment:
        safe_name = Path(file_name).name
        if (
            Path(safe_name).suffix.lower() not in ALLOWED_SUFFIXES
            or mime_type not in ALLOWED_MIME_TYPES
        ):
            raise ValueError("unsupported attachment type")
        if len(content) > self.settings.max_attachment_bytes:
            raise ValueError("attachment exceeds configured size limit")
        digest = hashlib.sha256(content).hexdigest()
        existing = await self.db.scalar(
            select(Attachment).where(
                Attachment.workspace_id == self.workspace_id, Attachment.sha256 == digest
            )
        )
        if existing:
            return existing

        attachment_id = new_uuid()
        path = await self.storage.save(attachment_id, safe_name, content)
        relative_path = path.relative_to(self.storage.root).as_posix()
        return await self.repo.create(
            id=attachment_id,
            workspace_id=self.workspace_id,
            file_name=safe_name,
            stored_path=relative_path,
            mime_type=mime_type,
            size_bytes=len(content),
            sha256=digest,
            processing_status=ProcessingStatus.PENDING,
            description=description,
            related_note_id=related_note_id,
            related_task_id=related_task_id,
        )

    async def get(self, attachment_id: str) -> Attachment:
        item = await self.repo.get(attachment_id, self.workspace_id)
        if item is None:
            raise NotFoundError("attachment not found")
        return item

    async def process(self, attachment_id: str) -> Attachment:
        item = await self.get(attachment_id)
        item.processing_status = ProcessingStatus.PROCESSING
        await self.db.flush()
        try:
            extraction = await self.processor.process(
                self.storage.resolve(item.stored_path), item.mime_type
            )
            item.extracted_text = extraction.extracted_text
            item.description = item.description or extraction.description
            item.processing_status = ProcessingStatus.COMPLETED
        except Exception:
            item.processing_status = ProcessingStatus.FAILED
            await self.db.flush()
            raise
        await self.db.flush()
        await self.db.refresh(item)
        return item
