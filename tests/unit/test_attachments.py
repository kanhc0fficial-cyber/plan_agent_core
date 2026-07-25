from agent_core.attachments.text_extractor import extract_text
from agent_core.config import Settings
from agent_core.models.attachment import Attachment
from agent_core.models.base import ProcessingStatus
from agent_core.services.attachments import AttachmentService


async def test_extract_utf8_text(tmp_path):
    path = tmp_path / "checkin.txt"
    path.write_text("今天注意力不错", encoding="utf-8")
    assert await extract_text(path, "text/plain") == "今天注意力不错"


async def test_missing_attachment_is_marked_failed(db):
    item = Attachment(
        workspace_id="default",
        file_name="missing.txt",
        stored_path="missing/missing.txt",
        mime_type="text/plain",
        size_bytes=1,
        sha256="0" * 64,
        processing_status=ProcessingStatus.PENDING,
    )
    db.add(item)
    await db.flush()
    try:
        await AttachmentService(db, "default", Settings()).process(item.id)
    except FileNotFoundError:
        pass
    assert item.processing_status == ProcessingStatus.FAILED
