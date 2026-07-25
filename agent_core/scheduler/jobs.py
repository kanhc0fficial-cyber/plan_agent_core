from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.config import Settings
from agent_core.models.base import JobStatus
from agent_core.models.scheduled_job import ScheduledJob
from agent_core.repositories.jobs import JobRepository

DEFAULT_JOBS = {
    "daily_overview": "daily_overview_time",
    "midday_task_check": "midday_check_time",
    "evening_task_check": "evening_check_time",
    "daily_review": "daily_review_time",
}


async def ensure_default_jobs(db: AsyncSession, settings: Settings) -> None:
    existing_types = set(
        await db.scalars(
            select(ScheduledJob.job_type).where(ScheduledJob.job_type.in_(DEFAULT_JOBS))
        )
    )
    repo = JobRepository(db)
    for job_type, setting_name in DEFAULT_JOBS.items():
        if job_type in existing_types:
            continue
        run_at = next_local_time(getattr(settings, setting_name), settings.default_timezone)
        await repo.create(
            job_type=job_type,
            payload_json={},
            run_at=run_at,
            repeat_rule="daily",
            status=JobStatus.PENDING,
            next_run_at=run_at,
        )


def next_local_time(value: str, timezone_name: str) -> datetime:
    hour_text, minute_text = value.split(":", maxsplit=1)
    timezone = ZoneInfo(timezone_name)
    now = datetime.now(timezone)
    candidate = now.replace(hour=int(hour_text), minute=int(minute_text), second=0, microsecond=0)
    if candidate <= now:
        candidate += timedelta(days=1)
    return candidate.astimezone(UTC)
