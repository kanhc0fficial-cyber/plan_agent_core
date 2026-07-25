from agent_core.agent.tools.registry import ToolRegistry
from agent_core.models.base import RunStatus
from agent_core.repositories.runs import RunRepository
from agent_core.repositories.sessions import SessionRepository


async def test_create_task_tool_is_validated_and_audited(db):
    session = await SessionRepository(db).create(workspace_id="default", channel="debug")
    run = await RunRepository(db).create(
        session_id=session.id,
        trigger_type="manual_debug",
        model="fake",
        input_text="创建任务",
        status=RunStatus.RUNNING,
    )
    result, call = await ToolRegistry(db, "default").execute(
        "create_task",
        {"title": "测试工具任务", "priority": "high"},
        run.id,
    )
    assert result["ok"] is True
    assert result["task"]["title"] == "测试工具任务"
    assert call.status == "completed"


async def test_unknown_tool_returns_stable_failure(db):
    session = await SessionRepository(db).create(workspace_id="default", channel="debug")
    run = await RunRepository(db).create(
        session_id=session.id,
        trigger_type="manual_debug",
        model="fake",
        input_text="bad tool",
        status=RunStatus.RUNNING,
    )
    result, call = await ToolRegistry(db, "default").execute("not_installed", {}, run.id)
    assert result["ok"] is False
    assert call.status == "failed"
