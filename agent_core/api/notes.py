from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.api.dependencies import workspace_id
from agent_core.db.session import get_db_session
from agent_core.schemas.notes import (
    MarkdownImportRequest,
    NoteCreate,
    NoteRead,
    NoteSearchRequest,
    NoteUpdate,
)
from agent_core.services.notes import NoteService

router = APIRouter(prefix="/notes", tags=["notes"])


def service(db: AsyncSession, workspace: str) -> NoteService:
    return NoteService(db, workspace)


@router.get("", response_model=list[NoteRead])
async def list_notes(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).list(limit, offset)


@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
async def create_note(
    body: NoteCreate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).create(body)


@router.post("/search", response_model=list[NoteRead])
async def search_notes(
    body: NoteSearchRequest,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).search(body.query, body.limit)


@router.post("/import-markdown", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
async def import_markdown(
    body: MarkdownImportRequest,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).create(
        NoteCreate(
            title=body.title,
            body_markdown=body.markdown,
            note_type=body.note_type,
            tags_json=body.tags,
            source="markdown_import",
        )
    )


@router.get("/{note_id}", response_model=NoteRead)
async def get_note(
    note_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).get(note_id)


@router.patch("/{note_id}", response_model=NoteRead)
async def update_note(
    note_id: str,
    body: NoteUpdate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).update(note_id, body)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    await service(db, workspace).soft_delete(note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{note_id}/export-markdown")
async def export_markdown(
    note_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    note = await service(db, workspace).get(note_id)
    return Response(
        content=f"# {note.title}\n\n{note.body_markdown}\n",
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{note.id}.md"'},
    )
