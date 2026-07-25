from __future__ import annotations

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.base import PlanStatus
from agent_core.models.plan import Plan
from agent_core.models.task import Task
from agent_core.repositories.plans import PlanRepository
from agent_core.repositories.tasks import TaskRepository
from agent_core.schemas.plans import PlanCreate, PlanUpdate
from agent_core.services import NotFoundError


class PlanService:
    def __init__(self, session: AsyncSession, workspace_id: str):
        self.session = session
        self.repo = PlanRepository(session)
        self.workspace_id = workspace_id

    async def list(self, status: PlanStatus | None = None) -> list[Plan]:
        return await self.repo.list_filtered(self.workspace_id, status)

    async def get(self, plan_id: str) -> Plan:
        plan = await self.repo.get(plan_id, self.workspace_id)
        if plan is None:
            raise NotFoundError("plan not found")
        return plan

    async def create(self, data: PlanCreate) -> Plan:
        return await self.repo.create(workspace_id=self.workspace_id, **data.model_dump())

    async def update(self, plan_id: str, data: PlanUpdate) -> Plan:
        return await self.repo.update(await self.get(plan_id), data.model_dump(exclude_unset=True))

    async def delete(self, plan_id: str) -> None:
        plan = await self.get(plan_id)
        await self.session.execute(update(Task).where(Task.plan_id == plan.id).values(plan_id=None))
        await self.repo.delete(plan)

    async def tasks(self, plan_id: str) -> list[Task]:
        await self.get(plan_id)
        return await TaskRepository(self.session).list_filtered(self.workspace_id, plan_id=plan_id)
