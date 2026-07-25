from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.config import Settings
from agent_core.models.base import JobStatus, ReminderStatus
from agent_core.models.scheduled_job import ScheduledJob
from agent_core.repositories.reminders import ReminderRepository
from agent_core.schemas.outbox import OutboxCreate
from agent_core.services.outbox import OutboxService

DAILY_MESSAGES = {
    "daily_overview": ("今日任务概览", "请查看今天的任务和到期事项。"),
    "midday_task_check": ("上午进展检查", "请检查上午任务进展并调整剩余安排。"),
    "evening_task_check": ("今日剩余任务", "请查看今天尚未完成的任务。"),
    "daily_review": ("每日执行摘要", "请回顾今天完成、推迟和未解决的事项。"),
}


class JobEvaluator:
    def __init__(self, db: AsyncSession, settings: Settings):
        self.db = db
        self.settings = settings

    async def evaluate(self, job: ScheduledJob) -> None:
        job.status = JobStatus.RUNNING
        await self.db.flush()
        now = datetime.now(UTC)
        try:
            if job.job_type == "fire_reminder":
                await self._fire_reminder(job, now)
            elif job.job_type in DAILY_MESSAGES:
                title, message = DAILY_MESSAGES[job.job_type]
                await self._queue_notification(title, message, {"job_id": job.id})
            else:
                raise ValueError(f"unsupported job type: {job.job_type}")
            job.last_run_at = now
            self._advance(job, now)
        except Exception:
            job.status = JobStatus.FAILED
            await self.db.flush()
            raise

    async def _fire_reminder(self, job: ScheduledJob, now: datetime) -> None:
        reminder_id = job.payload_json.get("reminder_id")
        reminder = await ReminderRepository(self.db).get(reminder_id)
        if reminder is None or reminder.status == ReminderStatus.CANCELLED:
            job.status = JobStatus.CANCELLED
            return
        await self._queue_notification(
            reminder.title,
            reminder.message,
            {"reminder_id": reminder.id, "task_id": reminder.task_id, "level": reminder.level},
        )
        reminder.fired_at = now
        if reminder.repeat_rule:
            reminder.trigger_at = _next_repeat(now, reminder.repeat_rule)
            reminder.status = ReminderStatus.SCHEDULED
        else:
            reminder.status = ReminderStatus.QUEUED

    async def _queue_notification(self, title: str, message: str, metadata: dict) -> None:
        await OutboxService(self.db).create(
            OutboxCreate(
                command_type="device.notification",
                target="android_primary",
                payload_json={"title": title, "message": message, **metadata},
            )
        )

    @staticmethod
    def _advance(job: ScheduledJob, now: datetime) -> None:
        if job.status == JobStatus.CANCELLED:
            return
        if job.repeat_rule in {"daily", "weekly"}:
            job.next_run_at = _next_repeat(now, job.repeat_rule)
            job.status = JobStatus.PENDING
        else:
            job.next_run_at = None
            job.status = JobStatus.COMPLETED


def _next_repeat(value: datetime, repeat_rule: str) -> datetime:
    return value + timedelta(days=1 if repeat_rule == "daily" else 7)
