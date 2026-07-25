from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.schemas.tasks import (
    TaskCreate,
    TaskProgressUpdate,
    TaskStatusUpdate,
    TaskTimeLog,
    TaskUpdate,
)
from agent_core.services.tasks import TaskService


async def execute(name: str, args: dict, db: AsyncSession, workspace_id: str) -> dict:
    service = TaskService(db, workspace_id)
    if name == "list_tasks":
        values = dict(args)
        limit = values.pop("limit")
        return {
            "ok": True,
            "tasks": [_compact(item) for item in await service.list(**values, limit=limit)],
        }
    if name == "get_task":
        return {"ok": True, "task": _compact(await service.get(args["id"]))}
    if name == "create_task":
        return {
            "ok": True,
            "task": _compact(await service.create(TaskCreate(**args, source="agent"))),
        }
    if name == "update_task":
        values = {key: value for key, value in args.items() if key != "id" and value is not None}
        return {
            "ok": True,
            "task": _compact(await service.update(args["id"], TaskUpdate(**values))),
        }
    if name == "set_task_status":
        data = TaskStatusUpdate(status=args["status"], reason=args["reason"], source="agent")
        return {"ok": True, "task": _compact(await service.set_status(args["id"], data))}
    if name == "update_task_progress":
        data = TaskProgressUpdate(progress=args["progress"], reason=args["reason"], source="agent")
        return {"ok": True, "task": _compact(await service.set_progress(args["id"], data))}
    if name == "log_task_time":
        data = TaskTimeLog(minutes=args["minutes"], reason=args["reason"], source="agent")
        return {"ok": True, "task": _compact(await service.log_time(args["id"], data))}
    raise KeyError(name)


def _compact(task) -> dict:  # type: ignore[no-untyped-def]
    return {
        "id": task.id,
        "title": task.title,
        "status": task.status,
        "priority": task.priority,
        "progress": task.progress,
        "scheduled_start": task.scheduled_start.isoformat() if task.scheduled_start else None,
        "deadline": task.deadline.isoformat() if task.deadline else None,
        "actual_minutes": task.actual_minutes,
    }
