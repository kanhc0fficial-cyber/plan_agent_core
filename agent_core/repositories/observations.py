from datetime import datetime

from sqlalchemy import select

from agent_core.models.observation import Observation
from agent_core.repositories.base import Repository


class ObservationRepository(Repository[Observation]):
    model = Observation

    async def list_filtered(
        self,
        workspace_id: str,
        *,
        observation_type: str | None = None,
        since: datetime | None = None,
        limit: int = 50,
    ) -> list[Observation]:
        query = select(Observation).where(Observation.workspace_id == workspace_id)
        if observation_type:
            query = query.where(Observation.observation_type == observation_type)
        if since:
            query = query.where(Observation.occurred_at >= since)
        return list(
            await self.session.scalars(query.order_by(Observation.occurred_at.desc()).limit(limit))
        )
