from datetime import datetime

from sqlalchemy import JSON, DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from agent_core.models.base import Base, JobStatus, TimestampMixin, UUIDPrimaryKeyMixin


class ScheduledJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "scheduled_jobs"
    __table_args__ = (Index("ix_jobs_status_next_run", "status", "next_run_at"),)

    job_type: Mapped[str] = mapped_column(String(80))
    payload_json: Mapped[dict] = mapped_column(JSON, default=dict)
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    repeat_rule: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[JobStatus] = mapped_column(String(20), default=JobStatus.PENDING)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
