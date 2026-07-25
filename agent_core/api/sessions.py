from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.api.dependencies import workspace_id
from agent_core.db.session import get_db_session
from agent_core.schemas.sessions import MessageRead, SessionCreate, SessionRead, SessionUpdate
from agent_core.services.sessions import SessionService

router = APIRouter(prefix="/sessions", tags=["sessions"])


def service(db: AsyncSession, workspace: str) -> SessionService:
    return SessionService(db, workspace)


@router.post("", response_model=SessionRead, status_code=status.HTTP_201_CREATED)
async def create_session(
    body: SessionCreate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).create(body)


@router.get("", response_model=list[SessionRead])
async def list_sessions(
    db: AsyncSession = Depends(get_db_session), workspace: str = Depends(workspace_id)
):
    return await service(db, workspace).list()


@router.get("/{session_id}", response_model=SessionRead)
async def get_session(
    session_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).get(session_id)


@router.patch("/{session_id}", response_model=SessionRead)
async def update_session(
    session_id: str,
    body: SessionUpdate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).update(session_id, body)


@router.get("/{session_id}/messages", response_model=list[MessageRead])
async def session_messages(
    session_id: str,
    limit: int = 100,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).messages(session_id, limit)


@router.post("/{session_id}/close", response_model=SessionRead)
async def close_session(
    session_id: str,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).close(session_id)
