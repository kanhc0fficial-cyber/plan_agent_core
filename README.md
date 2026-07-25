# Personal Agent Core

一个独立运行的个人计划、任务执行追踪与提醒核心。它管理笔记、计划、任务、观察、提醒、会话和附件；通过固定业务工具接入 OpenAI 兼容模型；通过 Outbox 与 Android、VoIP 和外部 Agent 解耦。

## 当前实现

- 笔记、计划、任务、任务历史、观察、提醒、会话与消息的完整 CRUD；
- SQLite FTS5 笔记全文搜索；
- OpenAI、MiniMax、DeepSeek 等 OpenAI 兼容端点的统一模型客户端；
- 29 个固定业务工具及参数校验、ToolCall 审计和最多 6 步工具循环；
- Session 最近消息、任务、提醒、观察、相关笔记上下文与长期摘要；
- 普通 Agent 响应、NDJSON 流式事件和运行中取消；
- 数据库 Scheduler、单次/每日/每周提醒和四个默认每日检查任务；
- Outbox claim/complete/fail 状态机；
- TXT、MD、文本型 PDF、PNG、JPG、WEBP 受控上传，文本提取与 SHA-256 去重；
- 设备事件到 Observation/Reminder 状态的转换；
- Alembic 初始迁移、调试页、导入导出和演示数据脚本。

## 架构边界

```text
HTTP API
  -> Application Service
    -> Agent Runtime / Domain Rules
      -> Repository
        -> SQLite / FTS5

Agent Runtime -> Fixed Tool Registry -> Application Service
Scheduler -> Outbox <- Android / VoIP / External Agent adapters
```

模型不能访问 Repository、文件系统或任意网络 API。附件只能通过上传接口进入受控目录。Scheduler 和 Agent 只写 Outbox；实际通知、全屏提醒、电话或外部 Agent 请求由未来的独立适配器执行。

## 快速开始

要求 Python 3.12 和 [uv](https://docs.astral.sh/uv/)。

```powershell
uv sync --extra dev
Copy-Item .env.example .env
uv run python run_dev.py
```

服务默认监听 `http://127.0.0.1:8000`：

- OpenAPI：`/docs`
- 健康检查：`/v1/health`
- 调试页：`/debug`

首次启动会创建 `data/agent.db`、FTS5 索引和默认工作区。若配置真实模型，请在 `.env` 中填写 `LLM_API_KEY`、`LLM_BASE_URL` 与 `LLM_MODEL`。

不配置模型密钥时，全部数据 API、附件、Scheduler 和 Outbox 仍可使用；`/v1/agent/turn` 与流式接口会明确返回 HTTP 503。

## 主要接口

统一前缀为 `/v1`：

- `/notes`、`/plans`、`/tasks`、`/observations`、`/reminders`：个人数据管理；
- `/sessions`：持续对话及消息历史；
- `/agent/turn`、`/agent/turn/stream`：普通和 NDJSON Agent 对话；
- `/agent/runs/{run_id}/cancel`：电话打断或 App 停止；
- `/attachments`：受控上传、下载和处理；
- `/events`：Android/外围设备标准事件；
- `/outbox/commands`：外围适配器领取与回写命令；
- `/health`：数据库、模型配置和 Scheduler 状态。

精确请求/响应 Schema 以运行中的 `/docs` 为准。

## 数据库迁移

```powershell
uv run alembic upgrade head
```

开发启动会自动补齐缺失表；受控部署应使用 Alembic。

## Scheduler

API 可在进程内运行 Scheduler；也可以单独启动：

```powershell
uv run python -m agent_core.scheduler.worker
```

Scheduler 只生成 Outbox 命令，不直接通知手机或拨打电话。外围适配器通过 `/v1/outbox/commands` 领取并回写执行结果。

默认每日任务时间来自 `.env`，不是提示词硬编码：08:00 今日概览、12:00 上午检查、18:00 剩余任务、23:00 每日回顾。所有持久化时间使用 UTC，展示和默认自然语言时间使用工作区时区。

## 数据脚本

```powershell
uv run python scripts/init_db.py
uv run python scripts/import_markdown.py C:\path\to\note.md
uv run python scripts/export_markdown.py
uv run python scripts/seed_demo_data.py
```

导入脚本只读取命令行明确指定的 Markdown 文件；Agent 本身没有任意文件读取能力。

## 测试

```powershell
uv run pytest
uv run ruff check .
```

当前默认套件覆盖 Repository、Service、固定工具、FakeModel Runtime、运行中取消、Session 摘要、Scheduler、附件和 API。默认测试不请求模型 API。真实模型测试使用 `live_model` 标记，必须显式配置密钥并选择运行。

## 边界

v1 是单用户、固定工作区系统，不提供浏览器、任意文件系统、通用网络 API、插件安装或多 Agent 自主协作能力。上传文件仅允许 TXT、MD、文本型 PDF、PNG、JPG 和 WEBP，并存入 `data/attachments` 的受控目录。
