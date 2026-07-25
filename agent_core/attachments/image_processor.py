from pathlib import Path


async def describe_image(_path: Path) -> str:
    """Reserved extension point for OCR or a vision model in phase two."""
    return ""
