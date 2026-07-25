from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.db.session import get_db_session
from agent_core.schemas.outbox import OutboxComplete, OutboxFail, OutboxRead
from agent_core.services.outbox import OutboxService

router = APIRouter(prefix="/outbox/commands", tags=["outbox"])


@router.get("", response_model=list[OutboxRead])
async def pending_commands(
    target: str | None = None, limit: int = 100, db: AsyncSession = Depends(get_db_session)
):
    return await OutboxService(db).pending(target, limit)


@router.post("/{command_id}/claim", response_model=OutboxRead)
async def claim_command(command_id: str, db: AsyncSession = Depends(get_db_session)):
    return await OutboxService(db).claim(command_id)


@router.post("/{command_id}/complete", response_model=OutboxRead)
async def complete_command(
    command_id: str, body: OutboxComplete, db: AsyncSession = Depends(get_db_session)
):
    return await OutboxService(db).complete(command_id, body.result_json)


@router.post("/{command_id}/fail", response_model=OutboxRead)
async def fail_command(
    command_id: str, body: OutboxFail, db: AsyncSession = Depends(get_db_session)
):
    return await OutboxService(db).fail(command_id, body.error_message)
