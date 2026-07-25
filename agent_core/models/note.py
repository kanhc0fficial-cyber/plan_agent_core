from sqlalchemy import JSON, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from agent_core.models.base import Base, NoteType, RecordStatus, TimestampMixin, UUIDPrimaryKeyMixin


class Note(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "notes"
    __table_args__ = (Index("ix_notes_workspace_status", "workspace_id", "status"),)

    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    body_markdown: Mapped[str] = mapped_column(Text, default="")
    note_type: Mapped[NoteType] = mapped_column(String(40), default=NoteType.OTHER)
    tags_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    status: Mapped[RecordStatus] = mapped_column(String(20), default=RecordStatus.ACTIVE)
    source: Mapped[str] = mapped_column(String(80), default="user")
