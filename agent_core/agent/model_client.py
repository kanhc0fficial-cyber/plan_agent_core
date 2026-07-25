from __future__ import annotations

import json
from typing import Protocol

from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from agent_core.config import Settings


class ModelToolCall(BaseModel):
    id: str
    name: str
    arguments: dict = Field(default_factory=dict)


class ModelResponse(BaseModel):
    text: str = ""
    tool_calls: list[ModelToolCall] = Field(default_factory=list)
    prompt_tokens: int | None = None
    completion_tokens: int | None = None

    def as_message(self) -> dict:
        message: dict = {"role": "assistant", "content": self.text or None}
        if self.tool_calls:
            message["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.name,
                        "arguments": json.dumps(call.arguments, ensure_ascii=False),
                    },
                }
                for call in self.tool_calls
            ]
        return message


class ModelClient(Protocol):
    async def complete(
        self, messages: list[dict], tools: list[dict], stream: bool = False
    ) -> ModelResponse: ...


class ModelNotConfiguredError(RuntimeError):
    pass


class OpenAICompatibleModelClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._client = (
            AsyncOpenAI(
                api_key=settings.llm_api_key,
                base_url=settings.llm_base_url,
                timeout=settings.llm_timeout_seconds,
            )
            if settings.llm_api_key
            else None
        )

    async def complete(
        self, messages: list[dict], tools: list[dict], stream: bool = False
    ) -> ModelResponse:
        if self._client is None:
            raise ModelNotConfiguredError("LLM_API_KEY is not configured")
        if stream:
            raise ValueError(
                "runtime performs stable non-streaming model calls and streams rendered output"
            )

        extra_body = {}
        if (
            self.settings.llm_thinking_type
            and self.settings.llm_base_url
            and "minimaxi.com" in self.settings.llm_base_url
        ):
            extra_body["thinking"] = {"type": self.settings.llm_thinking_type}
        response = await self._client.chat.completions.create(
            model=self.settings.llm_model,
            messages=messages,  # type: ignore[arg-type]
            tools=tools or None,  # type: ignore[arg-type]
            temperature=self.settings.llm_temperature,
            extra_body=extra_body or None,
        )
        choice = response.choices[0].message
        tool_calls = []
        for call in choice.tool_calls or []:
            try:
                arguments = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                arguments = {"_invalid_json": call.function.arguments}
            tool_calls.append(
                ModelToolCall(id=call.id, name=call.function.name, arguments=arguments)
            )
        return ModelResponse(
            text=choice.content or "",
            tool_calls=tool_calls,
            prompt_tokens=response.usage.prompt_tokens if response.usage else None,
            completion_tokens=response.usage.completion_tokens if response.usage else None,
        )
