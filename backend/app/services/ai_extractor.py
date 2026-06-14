import base64
import json
import re

import anthropic
from openai import AsyncOpenAI

from ..core.config import settings

EXTRACTION_SYSTEM_PROMPT = """You are an expert exam question parser. Extract ALL questions from the document, classify them, extract answers, and assign images.

## Question Types
- **choice**: Has A/B/C/D options
- **fill_blank**: Has blanks like _____ or (  )
- **application**: Requires math calculation. Signs: numbers with operators, area/volume/speed, totals/sums
- **short_answer**: Text-based answers (explain, describe, analyze, why, what is, etc.)

## Image Assignment (CRITICAL - REQUIRED for every question!)
- Document may contain [ImageN] sections with OCR text extracted from images
- You MUST analyze each [ImageN] section and determine which question(s) it belongs to
- Example: If question asks to describe a state transition diagram, and [Image0] contains text like "Execute, Ready, Blocked, Suspend, Activate", then that question should have image_indexes: [0]
- If [ImageN] content is the answer/illustration for a question, include N in that question's image_indexes
- One image can belong to multiple questions; one question can have multiple images
- Every question MUST have an image_indexes field (empty array [] if no matching images)

## Answer Extraction
- If the document has an answer following the question, extract it
- Answer may span multiple paragraphs until next question starts
- If no answer in document, set answer to null

## Output JSON (no markdown blocks):
{"questions": [{"question_text": "...", "question_type": "...", "options": [...], "answer": "text or null", "explanation": "text or null", "image_indexes": [0]}]}

## Rules
1. ONLY extract text that is a real exam question. A question must ask something or request an action (describe, explain, calculate, list, compare, etc.)
2. Skip non-question text entirely: page numbers, headers, footers, copyright, watermarks, decorative text, table of contents, chapter titles without questions
3. Skip text that is neither a question nor an answer — if it doesn't ask something AND doesn't answer a question, ignore it
4. [ImageN] content is NEVER a question — it's OCR from images that serve as ANSWERS or ILLUSTRATIONS
5. If [ImageN] looks like a question, it's an image of that question — still match it to the corresponding text question, don't create a duplicate
6. Use document answers when available, never fabricate
7. Assign images ONLY to questions whose content matches the image
8. image_indexes is MANDATORY in every question object
9. If [ImageN] doesn't match any question, leave image_indexes empty"""


def _truncate(text):
    max_chars = 80000
    if len(text) > max_chars:
        text = text[:max_chars] + "\n\n[Document truncated]"
    return (
        "Extract all questions from this document. "
        "If you see [ImageN] sections, analyze them and assign to matching questions via image_indexes:\n\n"
        "<document>\n" + text + "\n</document>\n\n"
        "Return JSON. Include image_indexes in EVERY question."
    )


def _parse_json(raw):
    raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    raw = re.sub(r"\s*```$", "", raw.strip())
    try:
        return json.loads(raw).get("questions", [])
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\"questions\"[\s\S]*\}", raw)
        if m:
            return json.loads(m.group(0)).get("questions", [])
        raise ValueError(f"AI response not valid JSON: {raw[:500]}")


async def _vision_qwen(images):
    client = AsyncOpenAI(api_key=settings.QWEN_API_KEY,
                         base_url="https://dashscope.aliyuncs.com/compatible-mode/v1")
    content = [{"type": "text", "text": "Extract ALL text from these images, including labels, arrows, diagram text."}]
    for img in images:
        content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64.b64encode(img).decode()}"}})
    resp = await client.chat.completions.create(model=settings.QWEN_VISION_MODEL, max_tokens=4096,
                                                messages=[{"role": "user", "content": content}])
    return resp.choices[0].message.content or ""


async def _vision_anthropic(images):
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    content = [{"type": "text", "text": "Extract ALL text from these images."}]
    for img in images:
        content.append({"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                                     "data": base64.b64encode(img).decode()}})
    resp = await client.messages.create(model=settings.ANTHROPIC_MODEL, max_tokens=4096,
                                        messages=[{"role": "user", "content": content}])
    return resp.content[0].text if resp.content else ""


async def _vision_openai(images):
    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    content = [{"type": "text", "text": "Extract ALL text from these images."}]
    for img in images:
        content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64.b64encode(img).decode()}"}})
    resp = await client.chat.completions.create(model=settings.OPENAI_MODEL, max_tokens=4096,
                                                messages=[{"role": "user", "content": content}])
    return resp.choices[0].message.content or ""


async def _extract_single_image_text(img):
    vp = settings.VISION_PROVIDER
    imgs = [img]
    if vp == "qwen" and settings.QWEN_API_KEY:
        return await _vision_qwen(imgs)
    if vp == "anthropic" and settings.ANTHROPIC_API_KEY:
        return await _vision_anthropic(imgs)
    if vp == "openai" and settings.OPENAI_API_KEY:
        return await _vision_openai(imgs)
    for p, key in [("qwen", settings.QWEN_API_KEY), ("anthropic", settings.ANTHROPIC_API_KEY),
                   ("openai", settings.OPENAI_API_KEY)]:
        if key:
            if p == "qwen": return await _vision_qwen(imgs)
            if p == "anthropic": return await _vision_anthropic(imgs)
            return await _vision_openai(imgs)
    return ""


async def _extract_questions_from_text(text):
    provider = settings.ACTIVE_PROVIDER

    if provider == "anthropic" and settings.ANTHROPIC_API_KEY:
        client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        resp = await client.messages.create(model=settings.ANTHROPIC_MODEL, max_tokens=8192,
                                            system=EXTRACTION_SYSTEM_PROMPT,
                                            messages=[{"role": "user", "content": _truncate(text)}])
        return _parse_json(resp.content[0].text)

    if provider == "qwen":
        client = AsyncOpenAI(api_key=settings.QWEN_API_KEY,
                             base_url="https://dashscope.aliyuncs.com/compatible-mode/v1")
        model = settings.QWEN_MODEL
    elif provider == "deepseek":
        client = AsyncOpenAI(api_key=settings.DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")
        model = settings.DEEPSEEK_MODEL
    elif provider == "openai":
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        model = settings.OPENAI_MODEL
    else:
        for p, key, m, url in [
            ("deepseek", settings.DEEPSEEK_API_KEY, settings.DEEPSEEK_MODEL, "https://api.deepseek.com"),
            ("qwen", settings.QWEN_API_KEY, settings.QWEN_MODEL, "https://dashscope.aliyuncs.com/compatible-mode/v1"),
            ("openai", settings.OPENAI_API_KEY, settings.OPENAI_MODEL, None),
            ("anthropic", settings.ANTHROPIC_API_KEY, settings.ANTHROPIC_MODEL, None),
        ]:
            if key:
                if p == "anthropic":
                    client_a = anthropic.AsyncAnthropic(api_key=key)
                    resp = await client_a.messages.create(model=m, max_tokens=8192, system=EXTRACTION_SYSTEM_PROMPT,
                                                          messages=[{"role": "user", "content": _truncate(text)}])
                    return _parse_json(resp.content[0].text)
                c = AsyncOpenAI(api_key=key, base_url=url) if url else AsyncOpenAI(api_key=key)
                resp = await c.chat.completions.create(model=m, max_tokens=8192,
                                                       messages=[{"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
                                                                 {"role": "user", "content": _truncate(text)}])
                return _parse_json(resp.choices[0].message.content or "")
        raise ValueError("No AI provider API key configured")

    resp = await client.chat.completions.create(model=model, max_tokens=8192,
                                                messages=[{"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
                                                          {"role": "user", "content": _truncate(text)}])
    return _parse_json(resp.choices[0].message.content or "")


def ai_results_to_questions(document_id, ai_questions):
    from ..models.question import Question
    import json as _json
    questions = []
    for i, aq in enumerate(ai_questions):
        img_indexes = aq.get("image_indexes") or []
        questions.append(Question(
            document_id=document_id,
            question_type=aq.get("question_type", "short_answer"),
            question_text=aq.get("question_text", "").strip(),
            options=aq.get("options"),
            extracted_answer=aq.get("answer"),
            extracted_explanation=aq.get("explanation"),
            image_indexes=_json.dumps(img_indexes) if (img_indexes and len(img_indexes) > 0) else None,
            order_index=i,
        ))
    return questions
