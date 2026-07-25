from pathlib import Path

from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from agent_core.config import get_settings
from agent_core.models import Base, Workspace

settings = get_settings()
Path(settings.data_dir).mkdir(parents=True, exist_ok=True)
engine: AsyncEngine = create_async_engine(
    settings.resolved_database_url,
    echo=settings.sql_echo,
    pool_pre_ping=True,
)


if settings.resolved_database_url.startswith("sqlite"):

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:  # type: ignore[no-untyped-def]
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


async def initialize_database() -> None:
    from agent_core.db.fts import ensure_note_fts
    from agent_core.db.session import async_session_factory

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        if settings.resolved_database_url.startswith("sqlite"):
            await ensure_note_fts(connection)

    async with async_session_factory() as session:
        existing = await session.scalar(
            select(Workspace).where(Workspace.id == settings.default_workspace_id)
        )
        if existing is None:
            session.add(
                Workspace(
                    id=settings.default_workspace_id,
                    name=settings.default_workspace_name,
                    description="Default single-user workspace",
                    timezone=settings.default_timezone,
                )
            )
            await session.commit()


async def database_is_healthy() -> bool:
    try:
        async with engine.connect() as connection:
            await connection.exec_driver_sql("SELECT 1")
        return True
    except Exception:
        return False
