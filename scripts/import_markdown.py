import argparse
import asyncio
from pathlib import Path

from agent_core.config import get_settings
from agent_core.db.engine import initialize_database
from agent_core.db.session import async_session_factory
from agent_core.models.base import NoteType
from agent_core.schemas.notes import NoteCreate
from agent_core.services.notes import NoteService


async def import_file(path: Path, title: str | None) -> None:
    settings = get_settings()
    await initialize_database()
    markdown = await asyncio.to_thread(path.read_text, encoding="utf-8")
    async with async_session_factory() as db:
        note = await NoteService(db, settings.default_workspace_id).create(
            NoteCreate(
                title=title or path.stem,
                body_markdown=markdown,
                note_type=NoteType.REFERENCE,
                source="markdown_import",
            )
        )
        await db.commit()
        print(f"Imported {path} as note {note.id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Import one Markdown file as a note")
    parser.add_argument("path", type=Path)
    parser.add_argument("--title")
    args = parser.parse_args()
    if not args.path.is_file() or args.path.suffix.lower() not in {".md", ".markdown"}:
        parser.error("path must be an existing Markdown file")
    asyncio.run(import_file(args.path.resolve(), args.title))


if __name__ == "__main__":
    main()
