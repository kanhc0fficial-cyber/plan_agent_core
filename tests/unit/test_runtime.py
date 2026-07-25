import asyncio

import pytest

from agent_core.agent.cancellation import cancellation_registry
from agent_core.agent.model_client import ModelResponse, ModelToolCall
from agent_core.agent.runtime import AgentRuntime, RunCancelledError
from agent_core.agent.session_summarizer import SessionSummarizer
from agent_core.config import Settings
from agent_core.repositories.sessions import SessionRepository
from agent_core.schemas.agent import AgentTurnRequest
from agent_core.services.tasks import TaskService


class FakeModelClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    async def complete(self, messages, tools, stream=False):
        self.calls += 1
        return self.responses.pop(0)


class BlockingModelClient:
    async def complete(self, messages, tools, stream=False):
        await asyncio.Event().wait()


def settings(max_steps: int = 6) -> Settings:
    return Settings(
        llm_api_key="fake",
        llm_model="fake-model",
        agent_max_steps=max_steps,
        scheduler_enabled=False,
    )


async def test_runtime_direct_answer(db):
    fake = FakeModelClient([ModelResponse(text="今天没有未完成任务。")])
    result = await AgentRuntime(db, "default", settings(), fake).run_turn(
        AgentTurnRequest(text="今天还有什么？")
    )
    assert result.text == "今天没有未完成任务。"
    assert result.speech_text == "今天没有未完成任务。"
    assert result.tool_calls == []


async def test_runtime_tool_then_answer(db):
    fake = FakeModelClient(
        [
            ModelResponse(
                tool_calls=[
                    ModelToolCall(
                        id="call-1",
                        name="create_task",
                        arguments={"title": "复习 ACF", "priority": "normal"},
                    )
                ]
            ),
            ModelResponse(text="已创建任务：复习 ACF。"),
        ]
    )
    result = await AgentRuntime(db, "default", settings(), fake).run_turn(
        AgentTurnRequest(text="创建一个复习 ACF 的任务")
    )
    tasks = await TaskService(db, "default").list()
    assert result.tool_calls[0].name == "create_task"
    assert result.tool_calls[0].status == "completed"
    assert [task.title for task in tasks] == ["复习 ACF"]


async def test_runtime_stops_at_max_steps(db):
    response = ModelResponse(tool_calls=[ModelToolCall(id="loop", name="list_tasks", arguments={})])
    fake = FakeModelClient([response, response])
    result = await AgentRuntime(db, "default", settings(max_steps=2), fake).run_turn(
        AgentTurnRequest(text="循环")
    )
    assert "步骤过多" in result.text
    assert fake.calls == 2


async def test_session_summary_at_twenty_messages(db):
    repo = SessionRepository(db)
    session = await repo.create(workspace_id="default", channel="app")
    for index in range(20):
        await repo.add_message(session, "user", f"消息 {index}", "text", "app")
    fake = FakeModelClient([ModelResponse(text="用户目标：完成测试。")])
    updated = await SessionSummarizer(db, "default", fake).maybe_update(session)
    assert updated is True
    assert session.summary == "用户目标：完成测试。"
    assert fake.calls == 1


async def test_runtime_cancels_inflight_model_call(db):
    started = asyncio.Event()
    run_id = None

    async def emit(event):
        nonlocal run_id
        if event["type"] == "turn_started":
            run_id = event["run_id"]
            started.set()

    runtime_task = asyncio.create_task(
        AgentRuntime(db, "default", settings(), BlockingModelClient()).run_turn(
            AgentTurnRequest(text="等待模型"), emit
        )
    )
    await asyncio.wait_for(started.wait(), timeout=1)
    assert run_id is not None
    assert await cancellation_registry.cancel(run_id) is True
    with pytest.raises(RunCancelledError):
        await asyncio.wait_for(runtime_task, timeout=1)
