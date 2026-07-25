from typing import Any, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.models.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class Repository[ModelT: Base]:
    model: type[ModelT]

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, entity_id: str, workspace_id: str | None = None) -> ModelT | None:
        query = select(self.model).where(self.model.id == entity_id)  # type: ignore[attr-defined]
        if workspace_id is not None and hasattr(self.model, "workspace_id"):
            query = query.where(self.model.workspace_id == workspace_id)  # type: ignore[attr-defined]
        return await self.session.scalar(query)

    async def list(
        self, workspace_id: str | None = None, *, limit: int = 50, offset: int = 0
    ) -> list[ModelT]:
        query = select(self.model)
        if workspace_id is not None and hasattr(self.model, "workspace_id"):
            query = query.where(self.model.workspace_id == workspace_id)  # type: ignore[attr-defined]
        if hasattr(self.model, "created_at"):
            query = query.order_by(self.model.created_at.desc())  # type: ignore[attr-defined]
        result = await self.session.scalars(query.offset(offset).limit(limit))
        return list(result)

    async def create(self, **values: Any) -> ModelT:
        entity = self.model(**values)
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def update(self, entity: ModelT, values: dict[str, Any]) -> ModelT:
        for key, value in values.items():
            setattr(entity, key, value)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def delete(self, entity: ModelT) -> None:
        await self.session.delete(entity)
        await self.session.flush()
