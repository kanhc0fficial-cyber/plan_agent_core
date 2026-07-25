from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.api.dependencies import workspace_id
from agent_core.config import Settings, get_settings
from agent_core.db.session import get_db_session
from agent_core.schemas.attachments import AttachmentRead
from agent_core.services.attachments import AttachmentService

router = APIRouter(prefix="/attachments", tags=["attachments"])


def service(db: AsyncSession, workspace: str, settings: Settings) -> AttachmentService:
    return AttachmentService(db, workspace, settings)


@router.post("", response_model=AttachmentRead, status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    file: UploadFile = File(...),
    description: str | None = Form(default=None),
    related_note_id: str | None = Form(default=None),
    related_task_id: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
    settings: Settings = Depends(get_settings),
):
    content = await file.read(settings.max_attachment_bytes + 1)
    try:
        return await service(db, workspace, settings).create(
            file.filename or "attachment",
            file.content_type or "application/octet-stream",
            content,
            description=description,
            related_note_id=related_note_id,
            related_task_id=related_task_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/{attachment_id}", response_model=AttachmentRead)
async def get_attachment(
    attachment_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
    settings: Settings = Depends(get_settings),
):
    return await service(db, workspace, settings).get(attachment_id)


@router.get("/{attachment_id}/file")
async def get_attachment_file(
    attachment_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
    settings: Settings = Depends(get_settings),
):
    attachment_service = service(db, workspace, settings)
    item = await attachment_service.get(attachment_id)
    path = attachment_service.storage.resolve(item.stored_path)
    return FileResponse(path, media_type=item.mime_type, filename=item.file_name)


@router.post("/{attachment_id}/process", response_model=AttachmentRead)
async def process_attachment(
    attachment_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
    settings: Settings = Depends(get_settings),
):
    return await service(db, workspace, settings).process(attachment_id)
