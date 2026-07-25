import asyncio
import contextlib
from datetime import UTC, datetime

import structlog
from sqlalchemy import select

from agent_core.config import Settings, get_settings
from agent_core.db.engine import initialize_database
from agent_core.db.session import async_session_factory
from agent_core.models.attachment import Attachment
from agent_core.models.base import ProcessingStatus
from agent_core.repositories.jobs import JobRepository
from agent_core.scheduler.evaluator import JobEvaluator
from agent_core.scheduler.jobs import ensure_default_jobs
from agent_core.services.attachments import AttachmentService

logger = structlog.get_logger(__name__)


class SchedulerWorker:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._task: asyncio.Task | None = None
        self.running = False

    async def start(self) -> None:
        if self._task is not None:
            return
        self.running = True
        self._task = asyncio.create_task(self._loop(), name="personal-agent-scheduler")

    async def stop(self) -> None:
        self.running = False
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None

    async def _loop(self) -> None:
        while self.running:
            try:
                await self.poll_once()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("scheduler_poll_failed")
            await asyncio.sleep(self.settings.scheduler_poll_seconds)

    async def poll_once(self) -> None:
        async with async_session_factory() as db:
            try:
                await ensure_default_jobs(db, self.settings)
                jobs = await JobRepository(db).due(datetime.now(UTC))
                evaluator = JobEvaluator(db, self.settings)
                for job in jobs:
                    try:
                        await evaluator.evaluate(job)
                    except Exception:
                        logger.exception(
                            "scheduled_job_failed", job_id=job.id, job_type=job.job_type
                        )

                pending_attachments = list(
                    await db.scalars(
                        select(Attachment)
                        .where(Attachment.processing_status == ProcessingStatus.PENDING)
                        .limit(10)
                    )
                )
                for attachment in pending_attachments:
                    try:
                        await AttachmentService(db, attachment.workspace_id, self.settings).process(
                            attachment.id
                        )
                    except Exception:
                        logger.exception(
                            "attachment_processing_failed", attachment_id=attachment.id
                        )
                await db.commit()
            except Exception:
                await db.rollback()
                raise


async def run_forever() -> None:
    settings = get_settings()
    await initialize_database()
    worker = SchedulerWorker(settings)
    await worker.start()
    try:
        await asyncio.Event().wait()
    finally:
        await worker.stop()


if __name__ == "__main__":
    asyncio.run(run_forever())
