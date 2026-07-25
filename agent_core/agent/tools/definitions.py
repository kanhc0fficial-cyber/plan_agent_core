from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from agent_core.models.base import PlanStatus, Priority, ReminderStatus, TaskStatus


class ToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EmptyArgs(ToolArgs):
    pass


class IdArgs(ToolArgs):
    id: str


class SearchNotesArgs(ToolArgs):
    query: str
    limit: int = Field(default=5, ge=1, le=20)


class CreateNoteArgs(ToolArgs):
    title: str
    body_markdown: str = ""
    note_type: str = "other"
    tags: list[str] = Field(default_factory=list)


class AppendNoteArgs(ToolArgs):
    id: str
    markdown: str


class UpdateNoteArgs(ToolArgs):
    id: str
    title: str | None = None
    body_markdown: str | None = None
    tags: list[str] | None = None


class ListPlansArgs(ToolArgs):
    status: PlanStatus | None = None


class CreatePlanArgs(ToolArgs):
    title: str
    description: str | None = None
    status: PlanStatus = PlanStatus.DRAFT
    priority: Priority = Priority.NORMAL
    start_date: str | None = None
    target_date: str | None = None
    progress: int = Field(default=0, ge=0, le=100)


class UpdatePlanArgs(ToolArgs):
    id: str
    title: str | None = None
    description: str | None = None
    status: PlanStatus | None = None
    priority: Priority | None = None
    target_date: str | None = None


class PlanProgressArgs(ToolArgs):
    id: str
    progress: int = Field(ge=0, le=100)


class ListTasksArgs(ToolArgs):
    status: TaskStatus | None = None
    plan_id: str | None = None
    priority: Priority | None = None
    overdue: bool = False
    limit: int = Field(default=30, ge=1, le=100)


class CreateTaskArgs(ToolArgs):
    title: str
    description: str | None = None
    plan_id: str | None = None
    parent_task_id: str | None = None
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    deadline: datetime | None = None
    priority: Priority = Priority.NORMAL
    estimated_minutes: int | None = Field(default=None, ge=0)


class UpdateTaskArgs(ToolArgs):
    id: str
    title: str | None = None
    description: str | None = None
    plan_id: str | None = None
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    deadline: datetime | None = None
    priority: Priority | None = None
    estimated_minutes: int | None = Field(default=None, ge=0)


class TaskStatusArgs(ToolArgs):
    id: str
    status: TaskStatus
    reason: str | None = None


class TaskProgressArgs(ToolArgs):
    id: str
    progress: int = Field(ge=0, le=100)
    reason: str | None = None


class LogTaskTimeArgs(ToolArgs):
    id: str
    minutes: int = Field(gt=0)
    reason: str | None = None


class RecordObservationArgs(ToolArgs):
    observation_type: str
    source: str = "agent"
    occurred_at: datetime | None = None
    value: dict = Field(default_factory=dict)
    summary: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    related_task_id: str | None = None
    related_plan_id: str | None = None


class ListObservationsArgs(ToolArgs):
    observation_type: str | None = None
    limit: int = Field(default=20, ge=1, le=100)


class ListRemindersArgs(ToolArgs):
    status: ReminderStatus | None = None


class CreateReminderArgs(ToolArgs):
    title: str
    message: str
    trigger_at: datetime
    level: int = Field(default=1, ge=1, le=5)
    task_id: str | None = None
    plan_id: str | None = None
    repeat_rule: str | None = Field(default=None, pattern=r"^(daily|weekly)?$")


class UpdateReminderArgs(ToolArgs):
    id: str
    title: str | None = None
    message: str | None = None
    trigger_at: datetime | None = None
    level: int | None = Field(default=None, ge=1, le=5)


class QueueCommandArgs(ToolArgs):
    payload: dict = Field(default_factory=dict)
    target: str
    available_at: datetime | None = None


class ToolSpec(BaseModel):
    name: str
    description: str
    args_model: type[BaseModel]

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def openai_definition(self) -> dict[str, Any]:
        schema = self.args_model.model_json_schema()
        schema["additionalProperties"] = False
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.description, "parameters": schema},
        }


TOOL_SPECS = [
    ToolSpec(name="search_notes", description="全文检索个人笔记", args_model=SearchNotesArgs),
    ToolSpec(name="get_note", description="读取一篇个人笔记", args_model=IdArgs),
    ToolSpec(name="create_note", description="创建个人笔记", args_model=CreateNoteArgs),
    ToolSpec(
        name="append_note", description="向个人笔记末尾追加 Markdown", args_model=AppendNoteArgs
    ),
    ToolSpec(name="update_note", description="更新个人笔记", args_model=UpdateNoteArgs),
    ToolSpec(name="archive_note", description="归档个人笔记", args_model=IdArgs),
    ToolSpec(name="list_plans", description="列出个人计划", args_model=ListPlansArgs),
    ToolSpec(name="get_plan", description="读取一个个人计划", args_model=IdArgs),
    ToolSpec(name="create_plan", description="创建个人计划", args_model=CreatePlanArgs),
    ToolSpec(name="update_plan", description="更新个人计划", args_model=UpdatePlanArgs),
    ToolSpec(
        name="update_plan_progress", description="更新计划完成比例", args_model=PlanProgressArgs
    ),
    ToolSpec(name="list_tasks", description="按条件列出任务", args_model=ListTasksArgs),
    ToolSpec(name="get_task", description="读取一个任务", args_model=IdArgs),
    ToolSpec(name="create_task", description="创建个人任务", args_model=CreateTaskArgs),
    ToolSpec(name="update_task", description="更新任务字段或安排时间", args_model=UpdateTaskArgs),
    ToolSpec(name="set_task_status", description="设置任务状态", args_model=TaskStatusArgs),
    ToolSpec(
        name="update_task_progress", description="更新任务完成比例", args_model=TaskProgressArgs
    ),
    ToolSpec(name="log_task_time", description="为任务追加实际用时", args_model=LogTaskTimeArgs),
    ToolSpec(
        name="record_observation",
        description="记录用户状态或环境观察",
        args_model=RecordObservationArgs,
    ),
    ToolSpec(
        name="list_observations", description="列出最近观察记录", args_model=ListObservationsArgs
    ),
    ToolSpec(
        name="summarize_recent_observations", description="汇总最近观察记录", args_model=EmptyArgs
    ),
    ToolSpec(name="list_reminders", description="列出提醒", args_model=ListRemindersArgs),
    ToolSpec(
        name="create_reminder",
        description="创建单次、每日或每周提醒",
        args_model=CreateReminderArgs,
    ),
    ToolSpec(name="update_reminder", description="更新提醒", args_model=UpdateReminderArgs),
    ToolSpec(name="cancel_reminder", description="取消提醒", args_model=IdArgs),
    ToolSpec(
        name="queue_notification",
        description="写入手机通知 Outbox 命令",
        args_model=QueueCommandArgs,
    ),
    ToolSpec(
        name="queue_fullscreen_alert",
        description="写入手机全屏提醒 Outbox 命令",
        args_model=QueueCommandArgs,
    ),
    ToolSpec(
        name="queue_outbound_call",
        description="写入主动电话 Outbox 命令",
        args_model=QueueCommandArgs,
    ),
    ToolSpec(
        name="queue_external_agent_request",
        description="写入受限外部 Agent 请求",
        args_model=QueueCommandArgs,
    ),
]


SPECS_BY_NAME = {spec.name: spec for spec in TOOL_SPECS}
