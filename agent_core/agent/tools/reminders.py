from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.schemas.reminders import ReminderCreate, ReminderUpdate
from agent_core.services.reminders import ReminderService


async def execute(name: str, args: dict, db: AsyncSession, workspace_id: str) -> dict:
    service = ReminderService(db, workspace_id)
    if name == "list_reminders":
        return {
            "ok": True,
            "reminders": [_compact(item) for item in await service.list(args["status"])],
        }
    if name == "create_reminder":
        item = await service.create(ReminderCreate(**args, created_by="agent"))
        return {"ok": True, "reminder": _compact(item)}
    if name == "update_reminder":
        values = {key: value for key, value in args.items() if key != "id" and value is not None}
        return {
            "ok": True,
            "reminder": _compact(await service.update(args["id"], ReminderUpdate(**values))),
        }
    if name == "cancel_reminder":
        return {"ok": True, "reminder": _compact(await service.cancel(args["id"]))}
    raise KeyError(name)


def _compact(item) -> dict:  # type: ignore[no-untyped-def]
    return {
        "id": item.id,
        "title": item.title,
        "status": item.status,
        "trigger_at": item.trigger_at.isoformat(),
        "level": item.level,
        "repeat_rule": item.repeat_rule,
    }
