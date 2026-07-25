from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.base import ReminderStatus
from agent_core.schemas.events import DeviceEventCreate, DeviceEventResult
from agent_core.schemas.observations import ObservationCreate
from agent_core.services.observations import ObservationService
from agent_core.services.reminders import ReminderService

REMINDER_EVENT_STATUS = {
    "notification_opened": ReminderStatus.OPENED,
    "notification_dismissed": ReminderStatus.DISMISSED,
    "notification_delivered": ReminderStatus.DELIVERED,
}


class EventService:
    def __init__(self, db: AsyncSession, workspace_id: str):
        self.db = db
        self.workspace_id = workspace_id

    async def handle(self, event: DeviceEventCreate) -> DeviceEventResult:
        value = dict(event.payload)
        value["event_id"] = event.event_id
        observation = await ObservationService(self.db, self.workspace_id).create(
            ObservationCreate(
                observation_type=event.event_type,
                source=event.source,
                occurred_at=event.occurred_at,
                value_json=value,
                summary=f"设备事件：{event.event_type}",
                related_task_id=event.payload.get("task_id"),
                related_plan_id=event.payload.get("plan_id"),
            )
        )
        action = "observation_recorded"
        reminder_id = event.payload.get("reminder_id")
        if reminder_id and event.event_type in REMINDER_EVENT_STATUS:
            await ReminderService(self.db, self.workspace_id).update(
                reminder_id,
                _status_update(REMINDER_EVENT_STATUS[event.event_type]),
            )
            action = "reminder_updated"
        return DeviceEventResult(observation_id=observation.id, action=action)


def _status_update(status: ReminderStatus):
    from agent_core.schemas.reminders import ReminderUpdate

    return ReminderUpdate(status=status)
