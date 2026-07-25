import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from agent_core.config import get_settings
from agent_core.db.engine import initialize_database
from agent_core.db.session import async_session_factory
from agent_core.models.plan import Plan
from agent_core.schemas.observations import ObservationCreate
from agent_core.schemas.plans import PlanCreate
from agent_core.schemas.reminders import ReminderCreate
from agent_core.schemas.tasks import TaskCreate
from agent_core.services.observations import ObservationService
from agent_core.services.plans import PlanService
from agent_core.services.reminders import ReminderService
from agent_core.services.tasks import TaskService

DEMO_TITLE = "[Demo] 开发个人 Agent"


async def main() -> None:
    settings = get_settings()
    await initialize_database()
    async with async_session_factory() as db:
        existing = await db.scalar(select(Plan).where(Plan.title == DEMO_TITLE))
        if existing:
            print(f"Demo data already exists: {existing.id}")
            return
        workspace = settings.default_workspace_id
        plan = await PlanService(db, workspace).create(
            PlanCreate(
                title=DEMO_TITLE,
                description="用于验证 Personal Agent Core 的演示计划",
                status="active",
                priority="high",
                progress=20,
            )
        )
        await TaskService(db, workspace).create(
            TaskCreate(
                title="验证核心 CRUD API",
                plan_id=plan.id,
                status="ready",
                priority="high",
                deadline=datetime.now(UTC) + timedelta(days=1),
                estimated_minutes=45,
                source="demo_seed",
            )
        )
        await ObservationService(db, workspace).create(
            ObservationCreate(
                observation_type="manual_checkin",
                source="demo_seed",
                value_json={"energy": 4, "mood": "focused"},
                summary="演示状态：精力良好，适合继续开发。",
            )
        )
        await ReminderService(db, workspace).create(
            ReminderCreate(
                title="检查 Agent 开发进度",
                message="请检查演示计划的剩余任务。",
                trigger_at=datetime.now(UTC) + timedelta(hours=1),
                level=2,
                created_by="demo_seed",
            )
        )
        await db.commit()
        print(f"Created demo plan: {plan.id}")


if __name__ == "__main__":
    asyncio.run(main())
