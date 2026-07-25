from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.agent.tools import notes, observations, plans, reminders, tasks
from agent_core.agent.tools.definitions import SPECS_BY_NAME, TOOL_SPECS
from agent_core.models.agent_run import ToolCall
from agent_core.repositories.runs import RunRepository
from agent_core.schemas.outbox import OutboxCreate
from agent_core.services.outbox import OutboxService

DOMAIN_BY_PREFIX = {
    "note": notes,
    "plan": plans,
    "task": tasks,
    "observation": observations,
    "reminder": reminders,
}

OUTBOX_TYPES = {
    "queue_notification": "device.notification",
    "queue_fullscreen_alert": "device.fullscreen_alert",
    "queue_outbound_call": "phone.outbound_call",
    "queue_external_agent_request": "external_agent.request",
}


class ToolRegistry:
    def __init__(self, db: AsyncSession, workspace_id: str):
        self.db = db
        self.workspace_id = workspace_id
        self.run_repo = RunRepository(db)

    def definitions(self) -> list[dict[str, Any]]:
        return [spec.openai_definition() for spec in TOOL_SPECS]

    async def execute(self, name: str, arguments: dict, run_id: str) -> tuple[dict, ToolCall]:
        call = await self.run_repo.add_tool_call(run_id, name, arguments)
        try:
            spec = SPECS_BY_NAME.get(name)
            if spec is None:
                raise ValueError(f"unknown tool: {name}")
            validated = spec.args_model.model_validate(arguments).model_dump()
            result = await self._dispatch(name, validated)
            call.status = "completed"
            call.result_json = result
        except (ValidationError, ValueError, KeyError) as exc:
            result = {"ok": False, "error": str(exc)}
            call.status = "failed"
            call.error_message = str(exc)
            call.result_json = result
        except Exception as exc:
            result = {"ok": False, "error": f"tool execution failed: {exc}"}
            call.status = "failed"
            call.error_message = str(exc)
            call.result_json = result
        call.completed_at = datetime.now().astimezone()
        await self.db.flush()
        return result, call

    async def _dispatch(self, name: str, arguments: dict) -> dict:
        if name in OUTBOX_TYPES:
            command = await OutboxService(self.db).create(
                OutboxCreate(
                    command_type=OUTBOX_TYPES[name],
                    payload_json=arguments["payload"],
                    target=arguments["target"],
                    available_at=arguments["available_at"],
                )
            )
            return {
                "ok": True,
                "command": {
                    "id": command.id,
                    "type": command.command_type,
                    "status": command.status,
                },
            }
        for token, module in DOMAIN_BY_PREFIX.items():
            if token in name:
                return await module.execute(name, arguments, self.db, self.workspace_id)
        raise ValueError(f"no handler for tool: {name}")
