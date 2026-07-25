import asyncio
from dataclasses import dataclass, field
from pathlib import Path

from agent_core.attachments.image_processor import describe_image
from agent_core.attachments.text_extractor import extract_text


@dataclass
class AttachmentExtraction:
    extracted_text: str = ""
    description: str = ""
    metadata: dict = field(default_factory=dict)


class DefaultAttachmentProcessor:
    async def process(self, path: Path, mime_type: str) -> AttachmentExtraction:
        text = await extract_text(path, mime_type)
        description = await describe_image(path) if mime_type.startswith("image/") else ""
        size_bytes = (await asyncio.to_thread(path.stat)).st_size
        return AttachmentExtraction(
            extracted_text=text,
            description=description,
            metadata={"mime_type": mime_type, "size_bytes": size_bytes},
        )
