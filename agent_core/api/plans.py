from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.api.dependencies import workspace_id
from agent_core.db.session import get_db_session
from agent_core.models.base import PlanStatus
from agent_core.schemas.plans import PlanCreate, PlanRead, PlanUpdate
from agent_core.schemas.tasks import TaskRead
from agent_core.services.plans import PlanService

router = APIRouter(prefix="/plans", tags=["plans"])


def service(db: AsyncSession, workspace: str) -> PlanService:
    return PlanService(db, workspace)


@router.get("", response_model=list[PlanRead])
async def list_plans(
    plan_status: PlanStatus | None = None,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).list(plan_status)


@router.post("", response_model=PlanRead, status_code=status.HTTP_201_CREATED)
async def create_plan(
    body: PlanCreate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).create(body)


@router.get("/{plan_id}", response_model=PlanRead)
async def get_plan(
    plan_id: str, db: AsyncSession = Depends(get_db_session), workspace: str = Depends(workspace_id)
):
    return await service(db, workspace).get(plan_id)


@router.patch("/{plan_id}", response_model=PlanRead)
async def update_plan(
    plan_id: str,
    body: PlanUpdate,
    db: AsyncSession = Depends(get_db_session),
    workspace: str = Depends(workspace_id),
):
    return await service(db, workspace).update(plan_id, body)


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_plan(
    plan_id: str, db: AsyncSession = Depends(get_db_session), workspace: str = Depends(workspace_id)
):
    await service(db, workspace).delete(plan_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{plan_id}/tasks", response_model=list[TaskRead])
async def plan_tasks(
    plan_id: str, db: AsyncSession = Depends(get_db_session), workspace: str = Depends(workspace_id)
):
    return await service(db, workspace).tasks(plan_id)
