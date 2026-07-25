from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from agent_core.models.base import Base, UUIDPrimaryKeyMixin, utc_now


class Observation(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "observations"
    __table_args__ = (Index("ix_observations_workspace_occurred", "workspace_id", "occurred_at"),)

    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), index=True)
    observation_type: Mapped[str] = mapped_column(String(80))
    source: Mapped[str] = mapped_column(String(80), default="user")
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    value_json: Mapped[dict] = mapped_column(JSON, default=dict)
    summary: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float)
    related_task_id: Mapped[str | None] = mapped_column(ForeignKey("tasks.id", ondelete="SET NULL"))
    related_plan_id: Mapped[str | None] = mapped_column(ForeignKey("plans.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
