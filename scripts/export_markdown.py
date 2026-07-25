import argparse
import asyncio
from pathlib import Path

from agent_core.config import get_settings
from agent_core.db.engine import initialize_database
from agent_core.db.session import async_session_factory
from agent_core.services.notes import NoteService


async def export_all(output: Path) -> None:
    settings = get_settings()
    await initialize_database()
    await asyncio.to_thread(output.mkdir, parents=True, exist_ok=True)
    async with async_session_factory() as db:
        notes = await NoteService(db, settings.default_workspace_id).list(limit=10_000)
        for note in notes:
            path = output / f"{note.id}.md"
            await asyncio.to_thread(
                path.write_text,
                f"# {note.title}\n\n{note.body_markdown}\n",
                encoding="utf-8",
            )
    print(f"Exported {len(notes)} notes to {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export all notes to Markdown")
    parser.add_argument("--output", type=Path, default=get_settings().data_dir / "exports")
    args = parser.parse_args()
    asyncio.run(export_all(args.output.resolve()))


if __name__ == "__main__":
    main()
