from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.schemas.plans import PlanCreate, PlanUpdate
from agent_core.services.plans import PlanService


async def execute(name: str, args: dict, db: AsyncSession, workspace_id: str) -> dict:
    service = PlanService(db, workspace_id)
    if name == "list_plans":
        return {
            "ok": True,
            "plans": [_compact(item) for item in await service.list(args["status"])],
        }
    if name == "get_plan":
        return {"ok": True, "plan": _compact(await service.get(args["id"]))}
    if name == "create_plan":
        values = dict(args)
        for key in ("start_date", "target_date"):
            if values[key]:
                values[key] = date.fromisoformat(values[key])
        return {"ok": True, "plan": _compact(await service.create(PlanCreate(**values)))}
    if name == "update_plan":
        values = {key: value for key, value in args.items() if key != "id" and value is not None}
        if values.get("target_date"):
            values["target_date"] = date.fromisoformat(values["target_date"])
        return {
            "ok": True,
            "plan": _compact(await service.update(args["id"], PlanUpdate(**values))),
        }
    if name == "update_plan_progress":
        return {
            "ok": True,
            "plan": _compact(
                await service.update(args["id"], PlanUpdate(progress=args["progress"]))
            ),
        }
    raise KeyError(name)


def _compact(plan) -> dict:  # type: ignore[no-untyped-def]
    return {
        "id": plan.id,
        "title": plan.title,
        "status": plan.status,
        "priority": plan.priority,
        "progress": plan.progress,
        "target_date": plan.target_date.isoformat() if plan.target_date else None,
    }
