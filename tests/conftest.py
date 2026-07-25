from collections.abc import AsyncIterator

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from agent_core.db.fts import ensure_note_fts
from agent_core.models import Base, Workspace


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        await ensure_note_fts(connection)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        session.add(
            Workspace(
                id="default",
                name="Test Vault",
                description="Isolated test workspace",
                timezone="Asia/Shanghai",
            )
        )
        await session.commit()
        yield session
        await session.rollback()
    await engine.dispose()
