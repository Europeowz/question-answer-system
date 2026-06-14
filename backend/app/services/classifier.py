import re
from dataclasses import dataclass, field

from .shared_types import Paragraph

QUESTION_TYPE_LABELS = {
    "choice": "选择题",
    "fill_blank": "填空题",
    "short_answer": "简答题",
    "application": "应用题",
}

CLASSIFICATION_RULES = [
    {
        "type": "choice",
        "patterns": [
            r"[A-D]\s*[.、]\s*\S",
            r"[①②③④⑤⑥⑦⑧]",
            r"选择|单选|多选|哪一?[项个].*正确|哪一?[项个].*错误",
            r"选出.*正确|选出.*错误|以下.*正确.*是|以下.*错误.*是",
        ],
        "option_pattern": r"([A-D])\s*[.、]\s*(.+)",
    },
    {
        "type": "fill_blank",
        "patterns": [
            r"[_＿]{2,}",
            r"（\s*）|\(\s*\)",
            r"填空|填入|填写|补全|填充|完形",
        ],
    },
    {
        "type": "application",
        "patterns": [
            # Strong: explicit math operators with numbers (e.g., "12×8", "3+5=8")
            r"\d+\s*[+\-×÷*/=]\s*\d+",
            # Strong: math keywords
            r"(?:计算|求解|算出|求得|求值|运算|求\s*.{0,10}(?:面积|周长|体积|长度|重量|速度|距离|多少|等于|总和|合计|总共|一共))",
            # Strong: explicit section labels
            r"应用题|计算题|解答题",
            # Medium: "how much/many?" with units and numbers (e.g., "花了多少钱")
            r"\d+[.]?\d*\s*[元钱米千米公里吨升毫升克千克].*[?？]",
            # Medium: explicit calculation in context
            r"(?:一共?|总共|合计|总和)\s*.*[?？]",
            # Medium: "求 X" pattern with "?" (but NOT 要求/需求/请求/寻求)
            r"(?<![要需请寻])\s*求\s*.+[?？]",
        ],
    },
    {
        "type": "short_answer",
        "patterns": [
            r"简述|简答|说明|解释|阐述|概述|描述|试述|试论",
            r"为什么|如何|怎样|什么[是叫]|谈谈|分析|比较|评价",
            r"[?？]",
        ],
    },
]


@dataclass
class ClassifiedQuestion:
    question_type: str
    question_text: str
    options: list[dict] | None = None
    extracted_answer: str | None = None
    extracted_explanation: str | None = None


def classify_paragraphs(paragraphs: list[Paragraph]) -> list[ClassifiedQuestion]:
    question_blocks = _group_into_blocks(paragraphs)
    classified = []

    for i, block in enumerate(question_blocks):
        full_text = "\n".join(p.text for p in block)

        # Skip blocks that are purely answer-marked content
        if _is_answer_block(full_text):
            continue

        if _is_question(full_text):
            q_type = _classify_block(block)
            options = _extract_options(full_text) if q_type == "choice" else None
            clean_text = _strip_inline_answers(full_text)

            # Look ahead: if the next block is non-question text, treat it as answer
            extracted_ans = None
            extracted_expl = None
            if i + 1 < len(question_blocks):
                next_text = "\n".join(p.text for p in question_blocks[i + 1])
                if not _is_question(next_text) and not _is_answer_block(next_text):
                    extracted_ans = next_text.strip()
                elif not _is_question(next_text):
                    # It's an answer-marked block — extract the content
                    extracted_ans = _strip_answer_markers(next_text)

            classified.append(ClassifiedQuestion(
                question_type=q_type,
                question_text=clean_text,
                options=options,
                extracted_answer=extracted_ans,
                extracted_explanation=extracted_expl,
            ))

    return classified


ANSWER_MARKER_STRIP_RE = re.compile(
    r"^\s*(?:【\s*(?:参考\s*)?答案\s*】|(?:参考\s*)?答案\s*[：:】]|"
    r"【\s*解析\s*】|解析\s*[：:】])\s*",
    re.IGNORECASE,
)


def _strip_answer_markers(text: str) -> str:
    """Remove answer/explanation markers from the beginning of text."""
    return ANSWER_MARKER_STRIP_RE.sub("", text).strip()


# Patterns that indicate text is a question (not an answer statement)
QUESTION_INDICATORS = [
    re.compile(r"[?？]"),                                         # Question mark (strongest signal)
    re.compile(r"什么|为何|为什么|如何|怎么|怎样"),  # Strong interrogative (always question-like)
    re.compile(r"(?:是否|能否|是不是|对不对|行不行).*[?？]|[?？].*(?:是否|能否)"),  # Weaker ones need ? context
    re.compile(r"哪[一几些个种类项]|谁[的是]?|何[时事处人]|多少|几[个种]"),  # Question words
    re.compile(r"请\s*(?:简述|说明|解释|分析|描述|回答|阐述|概述|介绍|谈谈|列举|指出|判断|比较|评价|归纳|概括|总结|试述|试论|简答|论述|填空|选择)"),  # Imperative
    re.compile(r"[A-D]\s*[.、]"),                               # A/B/C/D options
    re.compile(r"[_＿]{2,}"),                                     # Fill-in blanks
    re.compile(r"[（(]\s*[）)]"),                                 # Empty brackets
    re.compile(r"判断\s*(?:正误|对错|题)"),                       # True/false
    re.compile(r"^请"),                                           # Starts with "请"
]

# Sentence-start verb patterns (only match at beginning of text or after newline/period)
# These indicate a question-like request when they start a clause
QUESTION_START_VERBS = re.compile(
    r"(?:^|[\n。，,、])\s*"
    r"(?:试[述论析证]|谈[谈一]?|简[述答析介]|论[述证]|概[述括]|阐[述明]|"
    r"分[析辨]|比[较对]|评[述价判]|归[纳结]|(?<![要需请寻])求[证解得]|"
    r"说[明]|描[述]|列[举]|指[出]|判[断]|"
    r"求\s*(?:面积|周长|体积|长度|重量|速度|距离|值|解|答案|和|乘积|商|差|总数|个数)?)"
)


CHAPTER_HEADING_RE = re.compile(r"^第\s*[一二三四五六七八九十\d]+\s*[章节课]", re.IGNORECASE)


def _is_question(text: str) -> bool:
    """Check if text looks like a question rather than a plain statement/answer."""
    text_stripped = text.strip()
    if not text_stripped:
        return False

    # Chapter/section headings are not questions
    if CHAPTER_HEADING_RE.match(text_stripped):
        return False

    # Very short single-word or formula-only text is likely an answer
    if len(text_stripped) < 6 and not re.search(r"[?？]", text_stripped):
        # Short text must have a strong question marker
        if not re.search(r"填空|填入|选择|判断|简答|计算|求解", text_stripped):
            return False

    # Check against question indicator patterns
    for pat in QUESTION_INDICATORS:
        if pat.search(text_stripped):
            return True

    # Check sentence-start verb patterns (e.g., "试述...", "简述...", "求面积...")
    if QUESTION_START_VERBS.search(text_stripped):
        return True

    return False


ANSWER_BLOCK_PATTERNS = [
    re.compile(r"^\s*(?:参考\s*)?答案\s*[：:】]\s*\S", re.IGNORECASE),
    re.compile(r"^\s*解析\s*[：:】]\s*\S", re.IGNORECASE),
    re.compile(r"^\s*【\s*(?:参考\s*)?答案\s*】", re.IGNORECASE),
    re.compile(r"^\s*【\s*解析\s*】", re.IGNORECASE),
    re.compile(r"^\s*[A-Da-d]\s*$"),  # Standalone letter (answer only)
    re.compile(r"^\s*正确\s*(?:答案\s*)?[：:是为]", re.IGNORECASE),
]


def _is_answer_block(text: str) -> bool:
    """Check if a block of text looks like answers rather than questions."""
    lines = text.strip().split("\n")
    # If all lines are answer-like, block is answers
    answer_lines = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        for pat in ANSWER_BLOCK_PATTERNS:
            if pat.search(line):
                answer_lines += 1
                break
    # If more than 75% of non-empty lines look like answers, skip
    non_empty = [l for l in lines if l.strip()]
    if non_empty and answer_lines >= len(non_empty) * 0.75:
        return True
    return False


INLINE_ANSWER_RE = re.compile(
    r"\n?\s*(?:【\s*(?:参考\s*)?答案\s*】|(?:参考\s*)?答案\s*[：:】])\s*[A-Da-d]?\s*[^\n]*",
    re.IGNORECASE,
)


def _strip_inline_answers(text: str) -> str:
    """Remove inline answer markers from question text."""
    # Remove trailing "答案：X" lines
    cleaned = INLINE_ANSWER_RE.sub("", text)
    return cleaned.strip()


SECTION_HEADER_PATTERN = re.compile(
    r"^[（(]?\s*[一二三四五六七八九十]+[）)]?\s*[、.]?\s*(选择|单选|多选|填空|简答|简析|论述|问答|应用|计算|判断|综合|名词解释)"
)
SECTION_HEADER_PATTERN2 = re.compile(
    r"^(选择|单选|多选|填空|简答|简析|论述|问答|应用|计算|判断|综合|名词解释)\s*题"
)
ANSWER_SECTION_PATTERN = re.compile(
    r"参考\s*答案|试题\s*答案|标准\s*答案|答案\s*解析|参考\s*解答"
)
QUESTION_NUMBER_PATTERN = re.compile(r"^\s*(\d+)\s*[.、．]\s*")


def _group_into_blocks(paragraphs: list[Paragraph]) -> list[list[Paragraph]]:
    """Group paragraphs into question blocks."""
    # Phase 1: Find answer section boundary
    answer_start = len(paragraphs)
    for i, p in enumerate(paragraphs):
        if ANSWER_SECTION_PATTERN.search(p.text):
            answer_start = i
            break

    # Phase 2: Group question-paragraphs (before answer section) into sections
    question_paras = paragraphs[:answer_start]
    sections = _split_into_sections(question_paras)

    # Phase 3: Within each section, extract individual questions
    blocks = []
    for section_paras in sections:
        if not section_paras:
            continue
        # Skip pure heading sections (just section name with no question numbers)
        section_text = "\n".join(p.text for p in section_paras)
        if len(section_paras) == 1 and not QUESTION_NUMBER_PATTERN.search(section_text):
            continue
        blocks.extend(_split_section_into_questions(section_paras))

    return blocks


def _split_into_sections(paragraphs: list[Paragraph]) -> list[list[Paragraph]]:
    """Split paragraphs into sections based on section headers."""
    sections = []
    current = []

    for p in paragraphs:
        is_section_header = (
            p.style == "heading"
            or SECTION_HEADER_PATTERN.match(p.text.strip())
            or SECTION_HEADER_PATTERN2.match(p.text.strip())
        )
        if is_section_header and current:
            sections.append(current)
            current = [p]
        else:
            current.append(p)

    if current:
        sections.append(current)
    return sections


def _split_section_into_questions(section: list[Paragraph]) -> list[list[Paragraph]]:
    """Split a section into individual numbered questions."""
    questions = []
    current = []

    for p in section:
        is_numbered = QUESTION_NUMBER_PATTERN.match(p.text)
        if is_numbered and current:
            questions.append(current)
            current = [p]
        else:
            current.append(p)

    if current:
        questions.append(current)

    # If no numbered questions found, treat entire section as one
    if not questions:
        return []

    # Filter out blocks that are just section headers (no real question content)
    filtered = []
    for block in questions:
        text = "\n".join(p.text for p in block)
        # Skip blocks that are just section type names
        if SECTION_HEADER_PATTERN.match(text.strip()) or SECTION_HEADER_PATTERN2.match(text.strip()):
            continue
        filtered.append(block)

    return filtered


def _classify_block(block: list[Paragraph]) -> str:
    full_text = "\n".join(p.text for p in block)

    scores = {}
    for rule in CLASSIFICATION_RULES:
        score = 0
        for pattern in rule["patterns"]:
            matches = re.findall(pattern, full_text, re.IGNORECASE)
            score += len(matches)
        scores[rule["type"]] = score

    # Priority-based classification with thresholds
    if scores.get("choice", 0) > 0:
        return "choice"
    if scores.get("fill_blank", 0) > 0:
        return "fill_blank"

    app_score = scores.get("application", 0)

    # Application requires evidence:
    # - 2+ pattern matches = strong signal
    if app_score >= 2:
        return "application"
    # - Explicit label or math operator = strong signal
    if re.search(r"应用题|计算题", full_text):
        return "application"
    if re.search(r"\d+\s*[+\-×÷*/=]\s*\d+", full_text):
        return "application"
    # - Math word problem: has number(s) + (question mark OR math context) + 1 application match
    has_math_context = bool(re.search(r"面积|周长|体积|长度|重量|速度|距离|总和|合计", full_text))
    if app_score >= 1 and re.search(r"\d", full_text) and (re.search(r"[?？]", full_text) or has_math_context):
        return "application"

    return "short_answer"


def _extract_options(text: str) -> list[dict] | None:
    """Extract A/B/C/D options from choice question text."""
    option_pattern = r"([A-D])\s*[.、]\s*(.+?)(?=\n?[A-D]\s*[.、]|$)"
    matches = re.findall(option_pattern, text, re.DOTALL)

    if not matches or len(matches) < 2:
        return None

    return [{"label": m[0], "text": m[1].strip()} for m in matches]
