from __future__ import annotations

import asyncio
import contextlib
import json
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.agent.cancellation import cancellation_registry
from agent_core.agent.context_builder import ContextBuilder
from agent_core.agent.model_client import ModelClient
from agent_core.agent.response_renderer import render_response
from agent_core.agent.session_summarizer import SessionSummarizer
from agent_core.agent.tools.registry import ToolRegistry
from agent_core.config import Settings
from agent_core.models.base import RunStatus
from agent_core.repositories.runs import RunRepository
from agent_core.schemas.agent import AgentTurnRequest, AgentTurnResponse, ToolCallSummary
from agent_core.services.sessions import SessionService

EventSink = Callable[[dict], Awaitable[None]]


class RunCancelledError(Exception):
    pass


async def _noop_event(_event: dict) -> None:
    return None


class AgentRuntime:
    def __init__(
        self,
        db: AsyncSession,
        workspace_id: str,
        settings: Settings,
        model_client: ModelClient,
    ):
        self.db = db
        self.workspace_id = workspace_id
        self.settings = settings
        self.model_client = model_client
        self.sessions = SessionService(db, workspace_id)
        self.runs = RunRepository(db)
        self.tools = ToolRegistry(db, workspace_id)

    async def run_turn(
        self, request: AgentTurnRequest, event_sink: EventSink | None = None
    ) -> AgentTurnResponse:
        emit = event_sink or _noop_event
        session = await self.sessions.get_or_create(request.session_id, request.channel)
        await self.sessions.add_message(session, "user", request.text, request.channel)
        run = await self.runs.create(
            session_id=session.id,
            trigger_type=request.trigger_type,
            trigger_id=request.metadata.get("trigger_id"),
            model=self.settings.llm_model,
            input_text=request.text,
            status=RunStatus.RUNNING,
        )
        cancel_event = await cancellation_registry.register(run.id)
        await emit({"type": "turn_started", "run_id": run.id, "session_id": session.id})
        tool_summaries: list[ToolCallSummary] = []
        try:
            await emit({"type": "status", "value": "building_context"})
            messages = await ContextBuilder(self.db, self.workspace_id, self.settings).build(
                session, request.text, request.channel
            )
            step_count = 0
            prompt_tokens = 0
            completion_tokens = 0
            final_text = ""
            for current_step in range(1, self.settings.agent_max_steps + 1):
                step_count = current_step
                self._raise_if_cancelled(cancel_event)
                await emit({"type": "status", "value": "calling_model"})
                response = await self._complete_with_cancellation(
                    messages, self.tools.definitions(), cancel_event
                )
                prompt_tokens += response.prompt_tokens or 0
                completion_tokens += response.completion_tokens or 0
                if not response.tool_calls:
                    final_text = response.text.strip()
                    break

                messages.append(response.as_message())
                await self.sessions.add_message(
                    session,
                    "assistant",
                    json.dumps(response.as_message(), ensure_ascii=False),
                    request.channel,
                    "tool_call",
                )
                for requested_call in response.tool_calls:
                    self._raise_if_cancelled(cancel_event)
                    await emit({"type": "tool_started", "name": requested_call.name})
                    result, stored_call = await self.tools.execute(
                        requested_call.name, requested_call.arguments, run.id
                    )
                    tool_summaries.append(
                        ToolCallSummary(name=requested_call.name, status=stored_call.status)
                    )
                    tool_message = {
                        "role": "tool",
                        "tool_call_id": requested_call.id,
                        "content": json.dumps(result, ensure_ascii=False, default=str),
                    }
                    messages.append(tool_message)
                    await self.sessions.add_message(
                        session,
                        "tool",
                        tool_message["content"],
                        request.channel,
                        "tool_result",
                    )
                    await emit(
                        {
                            "type": "tool_finished",
                            "name": requested_call.name,
                            "status": stored_call.status,
                        }
                    )
            else:
                final_text = "本次处理步骤过多，我先停止继续执行。"

            self._raise_if_cancelled(cancel_event)
            if not final_text:
                final_text = "我没有生成有效回答，请换一种方式说明你的计划或任务需求。"
            rendered = render_response(final_text, request.channel)
            assistant_message = await self.sessions.add_message(
                session, "assistant", rendered.text, request.channel
            )
            await self.runs.complete(
                run,
                final_text=rendered.text,
                speech_text=rendered.speech_text,
                step_count=step_count,
            )
            run.prompt_tokens = prompt_tokens or None
            run.completion_tokens = completion_tokens or None
            await SessionSummarizer(self.db, self.workspace_id, self.model_client).maybe_update(
                session
            )
            await self.db.flush()
            for delta in _text_chunks(rendered.text):
                await emit({"type": "text_delta", "text": delta})
            await emit({"type": "turn_completed", "message_id": assistant_message.id})
            return AgentTurnResponse(
                session_id=session.id,
                run_id=run.id,
                message_id=assistant_message.id,
                text=rendered.text,
                speech_text=rendered.speech_text,
                tool_calls=tool_summaries,
            )
        except RunCancelledError:
            await self.runs.cancel(run)
            await self.db.flush()
            await emit({"type": "error", "code": "cancelled", "message": "运行已取消"})
            raise
        except Exception as exc:
            await self.runs.fail(run, str(exc))
            await self.db.flush()
            await emit({"type": "error", "code": "runtime_error", "message": str(exc)})
            raise
        finally:
            await cancellation_registry.unregister(run.id)

    @staticmethod
    def _raise_if_cancelled(cancel_event) -> None:  # type: ignore[no-untyped-def]
        if cancel_event.is_set():
            raise RunCancelledError

    async def _complete_with_cancellation(
        self, messages: list[dict], tools: list[dict], cancel_event: asyncio.Event
    ):
        model_task = asyncio.create_task(
            self.model_client.complete(messages=messages, tools=tools, stream=False)
        )
        cancel_task = asyncio.create_task(cancel_event.wait())
        done, _pending = await asyncio.wait(
            {model_task, cancel_task}, return_when=asyncio.FIRST_COMPLETED
        )
        if cancel_task in done and cancel_event.is_set():
            model_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await model_task
            raise RunCancelledError
        cancel_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await cancel_task
        return await model_task


def _text_chunks(text: str, size: int = 24) -> list[str]:
    return [text[index : index + size] for index in range(0, len(text), size)]
