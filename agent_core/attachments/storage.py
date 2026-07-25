import asyncio
from pathlib import Path


class AttachmentStorage:
    def __init__(self, root: Path):
        self.root = root.resolve()

    async def save(self, attachment_id: str, file_name: str, content: bytes) -> Path:
        safe_name = Path(file_name).name
        if not safe_name or safe_name in {".", ".."}:
            raise ValueError("invalid file name")
        directory = (self.root / attachment_id).resolve()
        if self.root not in directory.parents:
            raise ValueError("invalid attachment path")
        await asyncio.to_thread(directory.mkdir, parents=True, exist_ok=True)
        path = directory / safe_name
        await asyncio.to_thread(path.write_bytes, content)
        return path

    def resolve(self, stored_path: str) -> Path:
        path = (self.root / stored_path).resolve()
        if self.root not in path.parents or not path.is_file():
            raise FileNotFoundError("attachment file not found")
        return path
