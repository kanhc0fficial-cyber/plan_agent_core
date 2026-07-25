from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.schemas.observations import ObservationCreate
from agent_core.services.observations import ObservationService


async def execute(name: str, args: dict, db: AsyncSession, workspace_id: str) -> dict:
    service = ObservationService(db, workspace_id)
    if name == "record_observation":
        values = dict(args)
        values["value_json"] = values.pop("value")
        item = await service.create(ObservationCreate(**values))
        return {"ok": True, "observation": _compact(item)}
    if name == "list_observations":
        items = await service.list(args["observation_type"], limit=args["limit"])
        return {"ok": True, "observations": [_compact(item) for item in items]}
    if name == "summarize_recent_observations":
        return {"ok": True, "summary": (await service.summary()).model_dump()}
    raise KeyError(name)


def _compact(item) -> dict:  # type: ignore[no-untyped-def]
    return {
        "id": item.id,
        "type": item.observation_type,
        "occurred_at": item.occurred_at.isoformat(),
        "summary": item.summary,
        "value": item.value_json,
    }
