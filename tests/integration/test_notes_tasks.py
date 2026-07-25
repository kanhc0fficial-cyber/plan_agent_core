from agent_core.schemas.notes import NoteCreate
from agent_core.schemas.tasks import TaskCreate, TaskStatusUpdate
from agent_core.services.notes import NoteService
from agent_core.services.tasks import TaskService


async def test_note_fts_search(db):
    service = NoteService(db, "default")
    note = await service.create(
        NoteCreate(
            title="ACF 项目想法",
            body_markdown="仿真验证需要拆成三个步骤",
            note_type="reflection",
        )
    )
    results = await service.search("ACF 仿真")
    assert [item.id for item in results] == [note.id]


async def test_task_status_always_creates_history(db):
    service = TaskService(db, "default")
    task = await service.create(
        TaskCreate(title="完成第二章习题", status="planned", priority="high")
    )
    await service.set_status(task.id, TaskStatusUpdate(status="completed", reason="习题已核对"))
    history = await service.history(task.id)
    assert [item.event_type for item in history] == ["task_created", "completed"]
    assert task.progress == 100
    assert task.completed_at is not None
