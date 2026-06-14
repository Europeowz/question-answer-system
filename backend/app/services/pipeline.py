import asyncio
import os
import re
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from ..core.config import settings
from ..models.document import Document
from ..models.question import Question
from .classifier import classify_paragraphs
from .doc_parser import extract_text as doc_extract
from .docx_parser import extract_text as docx_extract
from .extractor import extract_answers
from .pdf_parser import extract_text as pdf_extract
from .ppt_parser import extract_text as ppt_extract
from .image_parser import extract_text as image_extract

PARSERS = {
    "docx": docx_extract,
    "doc": doc_extract,
    "ppt": ppt_extract,
    "pptx": ppt_extract,
    "pdf": pdf_extract,
    "png": image_extract,
    "jpg": image_extract,
    "jpeg": image_extract,
}

MSG = {
    "start": "Starting...",
    "extracting": "Extracting text...",
    "extracted": "Text extracted",
    "ai": "AI analyzing (please wait)...",
    "saving": "Saving results...",
    "done": "Done",
    "fallback": "AI failed, using rules",
    "rules": "Rule-based extraction...",
    "no_ai": "AI found no questions",
}

# Codepoints: diagram=22270, chart=29366, flow=27969, show=31034, state=22269, table=34920
DIAGRAM_CODEPOINTS = frozenset([22270, 29366, 27969, 31034, 22269, 34920])


def _has_diagram_kw(text: str) -> bool:
    return any(ord(c) in DIAGRAM_CODEPOINTS for c in text)


async def _update_progress(doc_id: str, db: AsyncSession, progress: int, message: str, status: str = "parsing"):
    doc = await db.get(Document, doc_id)
    if doc:
        doc.progress = progress
        doc.progress_message = message
        doc.status = status
        await db.commit()


async def process_document(document_id: str, file_path: str, file_type: str, db: AsyncSession):
    try:
        await _update_progress(document_id, db, 0, MSG["start"])

        parser = PARSERS.get(file_type)
        if not parser:
            raise ValueError(f"Unsupported file type: {file_type}")

        await _update_progress(document_id, db, 5, MSG["extracting"])
        result = await asyncio.to_thread(parser, file_path)
        await _update_progress(document_id, db, 15, MSG["extracted"])

        page_images: list[tuple[int, bytes]] = []
        if isinstance(result, tuple):
            paragraphs, page_images = result
        else:
            paragraphs = result

        page_map = _build_page_map(paragraphs)

        if page_images:
            _save_page_images(document_id, page_images)

        has_api_key = (
            settings.ANTHROPIC_API_KEY or settings.OPENAI_API_KEY
            or settings.DEEPSEEK_API_KEY or settings.QWEN_API_KEY
        )
        if has_api_key:
            try:
                image_texts = []
                if page_images:
                    for idx, (pg, img_bytes) in enumerate(page_images):
                        pct = 20 + idx * 5
                        msg = f"OCR image {idx + 1}/{len(page_images)}..."
                        await _update_progress(document_id, db, pct, msg)
                        try:
                            from .ai_extractor import _extract_single_image_text
                            txt = await _extract_single_image_text(img_bytes)
                            image_texts.append(f"[Image{idx}]\n{txt}")
                        except Exception as e:
                            image_texts.append(f"[Image{idx}] (OCR failed)")

                await _update_progress(document_id, db, 50, MSG["ai"])
                full_text = "\n\n".join(p.text for p in paragraphs)
                if not full_text.strip() and image_texts:
                    # Pure-image document: add a header so AI knows the context
                    full_text = "This document consists entirely of images. The text below was extracted via OCR from each image.\n\n"
                if image_texts:
                    full_text = full_text + "\n\n" + "\n\n".join(image_texts)
                ai_questions = await _do_ai_extraction(full_text)

                if not ai_questions:
                    raise ValueError(MSG["no_ai"])

                await _update_progress(document_id, db, 85, MSG["saving"])
                _store_questions(document_id, ai_questions, page_map, db)
                await _update_progress(document_id, db, 100, MSG["done"], "completed")
                return
            except Exception as e:
                await _update_progress(document_id, db, 30, MSG["fallback"])

        await _update_progress(document_id, db, 40, MSG["rules"])
        await _extract_with_regex(document_id, paragraphs, page_map, db)
        await _update_progress(document_id, db, 100, MSG["done"], "completed")

    except Exception as e:
        doc = await db.get(Document, document_id)
        if doc:
            doc.status = "failed"
            doc.error_message = str(e)
            await db.commit()
        raise


async def _do_ai_extraction(full_text: str) -> list[dict]:
    from .ai_extractor import _extract_questions_from_text
    return await _extract_questions_from_text(full_text)


def _store_questions(document_id: str, ai_questions: list[dict], page_map: dict, db):
    from .ai_extractor import ai_results_to_questions
    import json as _json

    questions = ai_results_to_questions(document_id, ai_questions)

    img_dir = Path(settings.UPLOAD_DIR) / "images" / document_id
    img_by_page: dict[int, list[int]] = {}
    all_img_indexes: list[int] = []
    if img_dir.exists():
        for f in sorted(img_dir.glob("*.png")):
            parts = f.stem.split("_")
            try:
                pg = int(parts[0][1:])
                idx = int(parts[1])
            except (ValueError, IndexError):
                continue
            img_by_page.setdefault(pg, []).append(idx)
            all_img_indexes.append(idx)

    for q in questions:
        q.page = _find_question_page(q.question_text, page_map)
        db.add(q)

    # Only use AI-assigned image_indexes. No fallback — wrong image is worse than no image.
    pass


async def _extract_with_regex(document_id: str, paragraphs: list, page_map: dict, db: AsyncSession):
    classified = classify_paragraphs(paragraphs)
    if not classified:
        return

    extracted = extract_answers(paragraphs, len(classified))
    for i, (ans, expl) in enumerate(extracted):
        if ans is not None and classified[i].extracted_answer is None:
            classified[i].extracted_answer = ans
        if expl is not None and classified[i].extracted_explanation is None:
            classified[i].extracted_explanation = expl

    for i, cq in enumerate(classified):
        question = Question(
            document_id=document_id,
            question_type=cq.question_type,
            question_text=cq.question_text,
            options=cq.options,
            extracted_answer=cq.extracted_answer,
            extracted_explanation=cq.extracted_explanation,
            page=_find_question_page(cq.question_text, page_map),
            order_index=i,
        )
        db.add(question)

    doc = await db.get(Document, document_id)
    doc.question_count = len(classified)
    await db.commit()


def _build_page_map(paragraphs: list) -> dict:
    pmap = {}
    for p in paragraphs:
        key = p.text.strip()[:60]
        if p.page and key not in pmap:
            pmap[key] = p.page
        short_key = p.text.strip()[:30]
        if p.page and short_key not in pmap:
            pmap[short_key] = p.page
    return pmap


def _find_question_page(question_text: str, page_map: dict) -> int | None:
    text = question_text.strip()
    for length in [60, 40, 30, 20, 15]:
        key = text[:length]
        if key in page_map:
            return page_map[key]
    best_page = None
    best_overlap = 0
    for para_text, page in page_map.items():
        if len(text) >= 10 and text[:20] in para_text:
            overlap = len(set(text) & set(para_text))
            if overlap > best_overlap:
                best_overlap = overlap
                best_page = page
    if best_page:
        return best_page
    for para_text, page in page_map.items():
        common = sum(1 for c in text[:30] if c in para_text[:60])
        if common >= 15:
            return page
    return None


def _save_page_images(document_id: str, page_images: list[tuple[int, bytes]]):
    img_dir = Path(settings.UPLOAD_DIR) / "images" / document_id
    img_dir.mkdir(parents=True, exist_ok=True)
    for i, (page_num, img_bytes) in enumerate(page_images):
        img_path = img_dir / f"p{page_num}_{i}.png"
        with open(img_path, "wb") as f:
            f.write(img_bytes)
