"""Parse standalone image files (PNG, JPG, JPEG) for the pipeline."""

from .shared_types import Paragraph


def extract_text(file_path: str) -> tuple[list[Paragraph], list[tuple[int, bytes]]]:
    """Read a standalone image file. Returns empty paragraphs + the image."""
    with open(file_path, "rb") as f:
        img_bytes = f.read()

    paragraphs = [Paragraph(text="[Image file - OCR will extract text]", style="body", page=1)]
    images = [(1, img_bytes)]

    return paragraphs, images
