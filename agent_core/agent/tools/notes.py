from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.base import NoteType
from agent_core.schemas.notes import NoteCreate, NoteUpdate
from agent_core.services.notes import NoteService


async def execute(name: str, args: dict, db: AsyncSession, workspace_id: str) -> dict:
    service = NoteService(db, workspace_id)
    if name == "search_notes":
        notes = await service.search(args["query"], args["limit"])
        return {"ok": True, "notes": [_compact(note, excerpt=True) for note in notes]}
    if name == "get_note":
        return {"ok": True, "note": _compact(await service.get(args["id"]), excerpt=False)}
    if name == "create_note":
        note = await service.create(
            NoteCreate(
                title=args["title"],
                body_markdown=args["body_markdown"],
                note_type=NoteType(args["note_type"]),
                tags_json=args["tags"],
                source="agent",
            )
        )
        return {"ok": True, "note": _compact(note)}
    if name == "append_note":
        return {"ok": True, "note": _compact(await service.append(args["id"], args["markdown"]))}
    if name == "update_note":
        values = {key: value for key, value in args.items() if key != "id" and value is not None}
        if "tags" in values:
            values["tags_json"] = values.pop("tags")
        return {
            "ok": True,
            "note": _compact(await service.update(args["id"], NoteUpdate(**values))),
        }
    if name == "archive_note":
        return {"ok": True, "note": _compact(await service.archive(args["id"]))}
    raise KeyError(name)


def _compact(note, excerpt: bool = False) -> dict:  # type: ignore[no-untyped-def]
    result = {"id": note.id, "title": note.title, "status": note.status, "tags": note.tags_json}
    if excerpt:
        result["excerpt"] = note.body_markdown[:800]
    elif note.body_markdown:
        result["body_markdown"] = note.body_markdown
    return result
