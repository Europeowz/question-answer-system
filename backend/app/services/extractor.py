import re

from .shared_types import Paragraph

ANSWER_SECTION_PATTERN = re.compile(
    r"参考\s*答案|试题\s*答案|标准\s*答案|答案\s*解析|参考\s*解答"
)

ANSWER_SECTION_MARKERS = [
    r"参考答案",
    r"参考解答",
    r"标准答案",
    r"试题答案",
    r"答案解析",
    r"答案",
    r"解答",
    r"解析",
]

INLINE_ANSWER_PATTERN = re.compile(
    r"(?:【\s*(?:参考\s*)?(?:答案|解答|解析)\s*】|(?:答案|解答|解析)\s*[：:】])\s*(.+?)(?=\n|$)",
    re.IGNORECASE,
)


def extract_answers(paragraphs: list[Paragraph], num_questions: int) -> list[tuple[str | None, str | None]]:
    results = [(None, None)] * num_questions

    # Strategy 1: Find a dedicated answer section
    answer_section_start = None
    for i, p in enumerate(paragraphs):
        for marker in ANSWER_SECTION_MARKERS:
            if re.search(marker, p.text):
                answer_section_start = i
                break
        if answer_section_start is not None:
            break

    if answer_section_start is not None:
        answer_entries = _extract_answer_entries(paragraphs[answer_section_start:])
        for i, (ans, expl) in enumerate(answer_entries):
            if i < num_questions and results[i][0] is None:
                results[i] = (ans, expl)

    # Strategy 2: Per-paragraph inline answer extraction
    # Look for "答案：xxx", "【答案】xxx", "解析：xxx" patterns in each paragraph
    inline_answers = []
    for i, p in enumerate(paragraphs):
        if answer_section_start is not None and i >= answer_section_start:
            break
        m = INLINE_ANSWER_PATTERN.search(p.text)
        if m:
            ans_text = m.group(1).strip() if m.lastindex else m.group(0).strip()
            if ans_text:
                inline_answers.append((i, ans_text))

    # Map inline answers to questions by proximity
    if inline_answers:
        question_positions = []
        for i, p in enumerate(paragraphs):
            if i >= (answer_section_start or len(paragraphs)):
                break
            if re.search(r"[?？]$", p.text.strip()) or re.search(r"^(\d+)\s*[.、．]", p.text):
                question_positions.append(i)

        for ans_idx, ans_text in inline_answers:
            # Find nearest preceding question
            closest_q = -1
            for qi, q_pos in enumerate(question_positions):
                if q_pos < ans_idx:
                    closest_q = qi
            if closest_q >= 0 and closest_q < num_questions and results[closest_q][0] is None:
                if len(ans_text) == 1 and ans_text.upper() in 'ABCD':
                    results[closest_q] = (ans_text.upper(), None)
                else:
                    # Strip "答案：" prefix from captured text
                    clean = re.sub(r"^(?:【\s*(?:参考\s*)?答案\s*】|(?:参考\s*)?答案\s*[：:】])\s*", "", ans_text)
                    results[closest_q] = (clean, None)

    # Strategy 3: Fallback — scan all paragraphs for answer-like patterns
    # that are directly adjacent to question-marked paragraphs
    if all(r[0] is None for r in results):
        _extract_adjacent_answers(paragraphs, results)

    return results


def _extract_adjacent_answers(paragraphs: list[Paragraph], results: list):
    """Try to find answers in paragraphs immediately following question paragraphs."""
    question_indices = []
    for i, p in enumerate(paragraphs):
        if re.search(r"[?？]$", p.text.strip()) or re.search(r"^(\d+)\s*[.、．]", p.text):
            question_indices.append(i)

    for qi in question_indices:
        # Assign question index based on order among detected questions
        q_order = question_indices.index(qi)
        if q_order >= len(results):
            continue
        if results[q_order][0] is not None:
            continue

        # Check next 1-2 paragraphs for answer markers
        for offset in range(1, 4):
            if qi + offset >= len(paragraphs):
                break
            next_text = paragraphs[qi + offset].text.strip()
            m = INLINE_ANSWER_PATTERN.search(next_text)
            if m:
                ans_text = m.group(1).strip()
                if len(ans_text) == 1 and ans_text.upper() in 'ABCD':
                    results[q_order] = (ans_text.upper(), None)
                else:
                    results[q_order] = (ans_text, None)
                break


SECTION_HEADER_RE = re.compile(
    r"^[（(]?\s*[一二三四五六七八九十]+[）)]?\s*[、.]?\s*"
    r"(选择|单选|多选|填空|简答|简析|论述|问答|应用|计算|判断|综合|名词解释)\s*题?"
)


def _extract_answer_entries(paragraphs: list[Paragraph]) -> list[tuple[str, str | None]]:
    """Extract answer entries in order, skipping section headers."""
    entries = []
    current_entry = None

    for p in paragraphs:
        text = p.text.strip()
        if not text:
            continue

        # Skip section headers and answer markers
        if ANSWER_SECTION_PATTERN.search(text) or SECTION_HEADER_RE.match(text):
            continue

        # Check if this is a numbered answer entry
        m = re.match(r"(\d+)\s*[.、．]\s*(.+)", text)
        if m:
            if current_entry:
                entries.append(current_entry)
            ans_text = m.group(2).strip()
            # Single letter = choice answer
            if len(ans_text) == 1 and ans_text.upper() in 'ABCD':
                current_entry = (ans_text.upper(), None)
            else:
                expl_parts = re.split(r"\n\s*解析\s*[:：]?", ans_text, maxsplit=1)
                if len(expl_parts) > 1:
                    current_entry = (expl_parts[0].strip(), expl_parts[1].strip())
                else:
                    current_entry = (ans_text, None)
        else:
            # Continuation of previous answer
            if current_entry:
                current_entry = (
                    current_entry[0],
                    (current_entry[1] + "\n" + text) if current_entry[1] else text,
                )

    if current_entry:
        entries.append(current_entry)

    return entries
