from sqlalchemy.ext.asyncio import AsyncSession

from agent_core.agent.model_client import ModelClient
from agent_core.models.session import Session
from agent_core.services.sessions import SessionService

SUMMARY_PROMPT = """请把下面的个人计划助手对话压缩成结构化中文摘要，只保留：
1. 用户当前目标；2. 已确认事实；3. 已完成动作；4. 尚未解决问题；
5. 重要偏好；6. 下一步事项。不要补充对话中没有的信息。"""


class SessionSummarizer:
    def __init__(self, db: AsyncSession, workspace_id: str, model_client: ModelClient):
        self.db = db
        self.workspace_id = workspace_id
        self.model_client = model_client

    async def maybe_update(self, session: Session) -> bool:
        messages = await SessionService(self.db, self.workspace_id).messages(session.id, 200)
        total_chars = sum(len(message.content) for message in messages)
        reached_threshold = len(messages) >= 20 or total_chars >= 12_000
        update_boundary = session.summary is None or len(messages) % 20 == 0
        if not reached_threshold or not update_boundary:
            return False
        transcript = "\n".join(f"{message.role}: {message.content}" for message in messages[-80:])
        response = await self.model_client.complete(
            messages=[
                {"role": "system", "content": SUMMARY_PROMPT},
                {"role": "user", "content": transcript},
            ],
            tools=[],
            stream=False,
        )
        if not response.text.strip():
            return False
        session.summary = response.text.strip()
        await self.db.flush()
        return True
