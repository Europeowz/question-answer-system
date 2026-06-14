import pdfplumber

from .shared_types import Paragraph


def extract_text(file_path: str) -> tuple[list[Paragraph], list[tuple[int, bytes]]]:
    paragraphs = []
    images: list[tuple[int, bytes]] = []

    with pdfplumber.open(file_path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            if text:
                for line in text.split("\n"):
                    line = line.strip()
                    if not line:
                        continue
                    style = "heading" if len(line) < 60 and not line.endswith("。") else "body"
                    paragraphs.append(Paragraph(text=line, style=style, page=page_num))

            # Extract embedded images
            has_embedded_images = False
            try:
                for img_info in page.images:
                    try:
                        img_bytes = _extract_image(page, img_info)
                        if img_bytes:
                            images.append((page_num, img_bytes))
                            has_embedded_images = True
                    except Exception:
                        continue
            except Exception:
                continue

            # Scanned PDF fallback: no text + no embedded images -> render page as image
            if not text and not has_embedded_images:
                try:
                    img_bytes = _render_page_as_image(page)
                    if img_bytes:
                        images.append((page_num, img_bytes))
                except Exception:
                    continue

    return paragraphs, images


def _render_page_as_image(page) -> bytes | None:
    """Render an entire PDF page as a PNG image (for scanned/image-only PDFs)."""
    try:
        import io as _io
        img = page.to_image(resolution=150)
        buf = _io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


def _extract_image(page, img_info: dict) -> bytes | None:
    """Extract a single image from a PDF page as PNG bytes."""
    try:
        import io as _io
        x0 = img_info.get("x0", 0)
        top = img_info.get("top", 0)
        x1 = img_info.get("x1", page.width)
        bottom = img_info.get("bottom", page.height)

        cropped = page.within_bbox((x0, top, x1, bottom))
        if cropped:
            img = cropped.to_image(resolution=150)
            buf = _io.BytesIO()
            img.save(buf, format="PNG")
            return buf.getvalue()
    except Exception:
        pass
    return None
