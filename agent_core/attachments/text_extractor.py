import asyncio
from pathlib import Path

from pypdf import PdfReader


async def extract_text(path: Path, mime_type: str) -> str:
    if mime_type in {"text/plain", "text/markdown"} or path.suffix.lower() in {".txt", ".md"}:
        data = await asyncio.to_thread(path.read_bytes)
        return data.decode("utf-8", errors="replace")
    if mime_type == "application/pdf" or path.suffix.lower() == ".pdf":
        return await asyncio.to_thread(_extract_pdf, path)
    if mime_type.startswith("image/"):
        return ""
    raise ValueError(f"unsupported attachment type: {mime_type}")


def _extract_pdf(path: Path) -> str:
    reader = PdfReader(path)
    return "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()
