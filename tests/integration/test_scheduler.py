from datetime import UTC, datetime, timedelta

from agent_core.config import Settings
from agent_core.repositories.jobs import JobRepository
from agent_core.repositories.outbox import OutboxRepository
from agent_core.scheduler.evaluator import JobEvaluator
from agent_core.schemas.reminders import ReminderCreate, ReminderUpdate
from agent_core.services.reminders import ReminderService


async def test_due_reminder_generates_outbox(db):
    reminder = await ReminderService(db, "default").create(
        ReminderCreate(
            title="做仿真",
            message="现在开始仿真",
            trigger_at=datetime.now(UTC) - timedelta(seconds=1),
            level=3,
        )
    )
    job = (await JobRepository(db).due(datetime.now(UTC)))[0]
    await JobEvaluator(db, Settings(scheduler_enabled=False)).evaluate(job)
    commands = await OutboxRepository(db).pending()
    assert commands[0].command_type == "device.notification"
    assert commands[0].payload_json["reminder_id"] == reminder.id


async def test_rescheduling_reminder_updates_job(db):
    service = ReminderService(db, "default")
    reminder = await service.create(
        ReminderCreate(
            title="复习",
            message="开始复习",
            trigger_at=datetime.now(UTC) + timedelta(hours=1),
        )
    )
    new_time = (datetime.now(UTC) + timedelta(hours=2)).replace(microsecond=0)
    await service.update(reminder.id, ReminderUpdate(trigger_at=new_time))
    jobs = await JobRepository(db).list(limit=10)
    assert jobs[0].next_run_at.replace(tzinfo=UTC) == new_time
