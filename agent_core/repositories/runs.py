from datetime import UTC, datetime

from sqlalchemy import select

from agent_core.models.agent_run import AgentRun, ToolCall
from agent_core.models.base import RunStatus
from agent_core.repositories.base import Repository


class RunRepository(Repository[AgentRun]):
    model = AgentRun

    async def complete(
        self, run: AgentRun, *, final_text: str, speech_text: str, step_count: int
    ) -> AgentRun:
        run.status = RunStatus.COMPLETED
        run.final_text = final_text
        run.speech_text = speech_text
        run.step_count = step_count
        run.completed_at = datetime.now(UTC)
        await self.session.flush()
        return run

    async def fail(self, run: AgentRun, error: str) -> AgentRun:
        run.status = RunStatus.FAILED
        run.error_message = error
        run.completed_at = datetime.now(UTC)
        await self.session.flush()
        return run

    async def cancel(self, run: AgentRun) -> AgentRun:
        if run.status == RunStatus.RUNNING:
            run.status = RunStatus.CANCELLED
            run.completed_at = datetime.now(UTC)
            await self.session.flush()
        return run

    async def add_tool_call(self, run_id: str, name: str, arguments: dict) -> ToolCall:
        call = ToolCall(run_id=run_id, tool_name=name, arguments_json=arguments)
        self.session.add(call)
        await self.session.flush()
        return call

    async def list_tool_calls(self, run_id: str) -> list[ToolCall]:
        return list(await self.session.scalars(select(ToolCall).where(ToolCall.run_id == run_id)))
