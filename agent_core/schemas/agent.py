from typing import Any

from pydantic import BaseModel, Field


class AgentTurnRequest(BaseModel):
    session_id: str | None = None
    channel: str = "app"
    text: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)
    trigger_type: str = "user_message"


class ToolCallSummary(BaseModel):
    name: str
    status: str


class AgentTurnResponse(BaseModel):
    session_id: str
    run_id: str
    message_id: str
    text: str
    speech_text: str
    tool_calls: list[ToolCallSummary]
