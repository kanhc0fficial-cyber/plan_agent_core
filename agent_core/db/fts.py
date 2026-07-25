from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

FTS_SETUP_STATEMENTS = [
    """
    CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
        note_id UNINDEXED,
        title,
        body_markdown,
        tokenize='unicode61'
    )
    """,
    """
    CREATE TRIGGER IF NOT EXISTS notes_fts_insert AFTER INSERT ON notes BEGIN
      INSERT INTO notes_fts(note_id, title, body_markdown)
      VALUES (new.id, new.title, new.body_markdown);
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS notes_fts_update AFTER UPDATE ON notes BEGIN
      DELETE FROM notes_fts WHERE note_id = old.id;
      INSERT INTO notes_fts(note_id, title, body_markdown)
      VALUES (new.id, new.title, new.body_markdown);
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS notes_fts_delete AFTER DELETE ON notes BEGIN
      DELETE FROM notes_fts WHERE note_id = old.id;
    END
    """,
    """
    INSERT INTO notes_fts(note_id, title, body_markdown)
    SELECT n.id, n.title, n.body_markdown FROM notes n
    WHERE NOT EXISTS (SELECT 1 FROM notes_fts f WHERE f.note_id = n.id)
    """,
]


async def ensure_note_fts(connection: AsyncConnection) -> None:
    for statement in FTS_SETUP_STATEMENTS:
        await connection.exec_driver_sql(statement)


def sanitize_fts_query(query: str) -> str:
    tokens = [token.strip("\"'()[]{}:*+-") for token in query.split()]
    return " OR ".join(f'"{token}"' for token in tokens if token)


async def search_note_ids(
    session: AsyncSession, workspace_id: str, query: str, limit: int = 5
) -> list[str]:
    fts_query = sanitize_fts_query(query)
    if not fts_query:
        return []
    rows = await session.execute(
        text(
            """
            SELECT f.note_id
            FROM notes_fts f
            JOIN notes n ON n.id = f.note_id
            WHERE notes_fts MATCH :query
              AND n.workspace_id = :workspace_id
              AND n.status = 'active'
            ORDER BY bm25(notes_fts, 0.0, 3.0, 1.0)
            LIMIT :limit
            """
        ),
        {"query": fts_query, "workspace_id": workspace_id, "limit": limit},
    )
    return list(rows.scalars())
