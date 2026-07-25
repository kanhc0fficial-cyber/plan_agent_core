import asyncio

from agent_core.db.engine import engine, initialize_database


async def main() -> None:
    await initialize_database()
    await engine.dispose()
    print("Database initialized.")


if __name__ == "__main__":
    asyncio.run(main())
