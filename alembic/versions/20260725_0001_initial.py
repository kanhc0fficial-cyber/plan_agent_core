"""Create the Personal Agent Core v1 schema.

Revision ID: 20260725_0001
Revises:
Create Date: 2026-07-25
"""

from collections.abc import Sequence

from agent_core.db.fts import FTS_SETUP_STATEMENTS
from agent_core.models import Base
from alembic import op

revision: str = "20260725_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())
    if op.get_bind().dialect.name == "sqlite":
        for statement in FTS_SETUP_STATEMENTS:
            op.execute(statement)


def downgrade() -> None:
    if op.get_bind().dialect.name == "sqlite":
        op.execute("DROP TABLE IF EXISTS notes_fts")
    Base.metadata.drop_all(bind=op.get_bind())
