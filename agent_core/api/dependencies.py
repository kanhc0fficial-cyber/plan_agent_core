from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.config import Settings, get_settings
from agent_core.db.session import get_db_session


def workspace_id(settings: Settings = Depends(get_settings)) -> str:
    return settings.default_workspace_id


DBSession = AsyncSession
DbDep = Depends(get_db_session)
WorkspaceDep = Depends(workspace_id)
