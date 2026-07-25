from sqlalchemy import case, select

from agent_core.db.fts import search_note_ids
from agent_core.models.base import RecordStatus
from agent_core.models.note import Note
from agent_core.repositories.base import Repository


class NoteRepository(Repository[Note]):
    model = Note

    async def list_active(self, workspace_id: str, limit: int = 50, offset: int = 0) -> list[Note]:
        result = await self.session.scalars(
            select(Note)
            .where(Note.workspace_id == workspace_id, Note.status != RecordStatus.DELETED)
            .order_by(Note.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result)

    async def search(self, workspace_id: str, query: str, limit: int = 5) -> list[Note]:
        ids = await search_note_ids(self.session, workspace_id, query, limit)
        if not ids:
            return []
        order = case({note_id: index for index, note_id in enumerate(ids)}, value=Note.id)
        result = await self.session.scalars(select(Note).where(Note.id.in_(ids)).order_by(order))
        return list(result)
