from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from agent_core.models.base import Base, ReminderStatus, TimestampMixin, UUIDPrimaryKeyMixin


class Reminder(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "reminders"
    __table_args__ = (
        CheckConstraint("level >= 1 AND level <= 5", name="ck_reminder_level"),
        Index("ix_reminders_status_trigger", "status", "trigger_at"),
    )

    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    task_id: Mapped[str | None] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"))
    plan_id: Mapped[str | None] = mapped_column(ForeignKey("plans.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(300))
    message: Mapped[str] = mapped_column(Text)
    trigger_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    level: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[ReminderStatus] = mapped_column(String(20), default=ReminderStatus.SCHEDULED)
    repeat_rule: Mapped[str | None] = mapped_column(String(120))
    created_by: Mapped[str] = mapped_column(String(80), default="user")
    fired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
