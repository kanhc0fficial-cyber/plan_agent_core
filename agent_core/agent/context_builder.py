from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.agent.prompts import build_system_prompt
from agent_core.config import Settings
from agent_core.models.base import ReminderStatus, TaskStatus, as_utc
from agent_core.models.session import Session
from agent_core.services.notes import NoteService
from agent_core.services.observations import ObservationService
from agent_core.services.reminders import ReminderService
from agent_core.services.sessions import SessionService
from agent_core.services.tasks import TaskService

ACTIVE_STATUSES = {
    TaskStatus.INBOX,
    TaskStatus.PLANNED,
    TaskStatus.READY,
    TaskStatus.IN_PROGRESS,
    TaskStatus.BLOCKED,
}


class ContextBuilder:
    def __init__(self, db: AsyncSession, workspace_id: str, settings: Settings):
        self.db = db
        self.workspace_id = workspace_id
        self.settings = settings

    async def build(self, session: Session, current_input: str, channel: str) -> list[dict]:
        now_utc = datetime.now(UTC)
        now_local = now_utc.astimezone(ZoneInfo(self.settings.default_timezone))
        session_service = SessionService(self.db, self.workspace_id)
        task_service = TaskService(self.db, self.workspace_id)
        reminder_service = ReminderService(self.db, self.workspace_id)
        observation_service = ObservationService(self.db, self.workspace_id)

        recent_messages = await session_service.messages(
            session.id, self.settings.agent_recent_messages
        )
        tasks = await task_service.list(limit=45)
        active_tasks = [task for task in tasks if task.status in ACTIVE_STATUSES][:30]
        overdue_tasks = [
            task
            for task in tasks
            if task.deadline and as_utc(task.deadline) < now_utc and task.status in ACTIVE_STATUSES
        ][:15]
        reminders = [
            item
            for item in await reminder_service.list(ReminderStatus.SCHEDULED)
            if as_utc(item.trigger_at) <= now_utc + timedelta(hours=24)
        ][:20]
        observations = await observation_service.list(limit=20)
        notes = await NoteService(self.db, self.workspace_id).search(current_input, 5)

        state = {
            "session_summary": session.summary,
            "active_tasks": [_task_summary(task) for task in active_tasks],
            "overdue_tasks": [_task_summary(task) for task in overdue_tasks],
            "next_24h_reminders": [
                {
                    "title": item.title,
                    "trigger_at": item.trigger_at.isoformat(),
                    "level": item.level,
                }
                for item in reminders
            ],
            "recent_observations": [
                {
                    "type": item.observation_type,
                    "occurred_at": item.occurred_at.isoformat(),
                    "summary": item.summary,
                    "value": item.value_json,
                }
                for item in observations
            ],
            "relevant_notes": [
                {"title": note.title, "excerpt": note.body_markdown[:800]} for note in notes
            ],
        }
        messages: list[dict] = [
            {
                "role": "system",
                "content": build_system_prompt(now_local, channel, self.settings.default_timezone),
            },
            {"role": "system", "content": f"当前个人数据摘要：{state}"},
        ]
        messages.extend(
            {"role": message.role, "content": message.content}
            for message in recent_messages
            if message.role in {"user", "assistant", "tool"}
        )
        return messages


def _task_summary(task) -> dict:  # type: ignore[no-untyped-def]
    return {
        "id": task.id,
        "title": task.title,
        "status": task.status,
        "priority": task.priority,
        "scheduled_start": task.scheduled_start.isoformat() if task.scheduled_start else None,
        "deadline": task.deadline.isoformat() if task.deadline else None,
        "progress": task.progress,
    }
