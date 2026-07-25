from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.observation import Observation
from agent_core.repositories.observations import ObservationRepository
from agent_core.schemas.observations import ObservationCreate, ObservationSummary


class ObservationService:
    def __init__(self, session: AsyncSession, workspace_id: str):
        self.repo = ObservationRepository(session)
        self.workspace_id = workspace_id

    async def create(self, data: ObservationCreate) -> Observation:
        values = data.model_dump()
        values["occurred_at"] = values["occurred_at"] or datetime.now(UTC)
        return await self.repo.create(workspace_id=self.workspace_id, **values)

    async def list(
        self, observation_type: str | None = None, since: datetime | None = None, limit: int = 50
    ) -> list[Observation]:
        return await self.repo.list_filtered(
            self.workspace_id, observation_type=observation_type, since=since, limit=limit
        )

    async def summary(self, limit: int = 100) -> ObservationSummary:
        observations = await self.list(limit=limit)
        counts = Counter(item.observation_type for item in observations)
        summaries = [item.summary for item in observations if item.summary][:10]
        return ObservationSummary(
            count=len(observations), by_type=dict(counts), recent_summaries=summaries
        )
