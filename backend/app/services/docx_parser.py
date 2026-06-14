from docx import Document as DocxDocument

from .shared_types import Paragraph


def extract_text(file_path: str) -> list[Paragraph]:
    doc = DocxDocument(file_path)
    paragraphs = []
    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        style_name = p.style.name if p.style else ""
        if "Heading" in style_name or "heading" in style_name or "Title" in style_name:
            style = "heading"
        elif p.style.name and "List" in p.style.name:
            style = "list_item"
        else:
            style = "body"
        paragraphs.append(Paragraph(text=text, style=style))
    return paragraphs
