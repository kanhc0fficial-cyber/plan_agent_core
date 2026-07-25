from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.base import RecordStatus
from agent_core.models.note import Note
from agent_core.repositories.notes import NoteRepository
from agent_core.schemas.notes import NoteCreate, NoteUpdate
from agent_core.services import NotFoundError


class NoteService:
    def __init__(self, session: AsyncSession, workspace_id: str):
        self.repo = NoteRepository(session)
        self.workspace_id = workspace_id

    async def list(self, limit: int = 50, offset: int = 0) -> list[Note]:
        return await self.repo.list_active(self.workspace_id, limit, offset)

    async def get(self, note_id: str) -> Note:
        note = await self.repo.get(note_id, self.workspace_id)
        if note is None or note.status == RecordStatus.DELETED:
            raise NotFoundError("note not found")
        return note

    async def create(self, data: NoteCreate) -> Note:
        return await self.repo.create(workspace_id=self.workspace_id, **data.model_dump())

    async def update(self, note_id: str, data: NoteUpdate) -> Note:
        return await self.repo.update(await self.get(note_id), data.model_dump(exclude_unset=True))

    async def append(self, note_id: str, markdown: str) -> Note:
        note = await self.get(note_id)
        separator = "\n\n" if note.body_markdown else ""
        return await self.repo.update(
            note, {"body_markdown": note.body_markdown + separator + markdown}
        )

    async def archive(self, note_id: str) -> Note:
        return await self.repo.update(await self.get(note_id), {"status": RecordStatus.ARCHIVED})

    async def soft_delete(self, note_id: str) -> Note:
        return await self.repo.update(await self.get(note_id), {"status": RecordStatus.DELETED})

    async def search(self, query: str, limit: int = 5) -> list[Note]:
        return await self.repo.search(self.workspace_id, query, limit)
