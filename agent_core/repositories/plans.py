from sqlalchemy import select

from agent_core.models.base import PlanStatus
from agent_core.models.plan import Plan
from agent_core.repositories.base import Repository


class PlanRepository(Repository[Plan]):
    model = Plan

    async def list_filtered(
        self, workspace_id: str, status: PlanStatus | None = None
    ) -> list[Plan]:
        query = select(Plan).where(Plan.workspace_id == workspace_id)
        if status is not None:
            query = query.where(Plan.status == status)
        return list(await self.session.scalars(query.order_by(Plan.updated_at.desc())))
