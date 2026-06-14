import re

import anthropic
from openai import AsyncOpenAI

from ..core.config import settings
from ..models.question import Question

PROMPTS = {
    "choice": """你是一位学科老师。请为下面的选择题提供答案和详细解析。

题目：{question_text}
选项：
{options_text}

请按以下格式回复（严格遵守）：
答案：[填写正确选项字母]
解析：[提供详细的解题思路和知识点讲解]""",

    "fill_blank": """你是一位学科老师。请为下面的填空题提供答案和解析。

题目：{question_text}

请按以下格式回复（严格遵守）：
答案：[填写应填入的内容]
解析：[提供详细的解题思路和知识点讲解]""",

    "short_answer": """你是一位学科老师。请为下面的简答题提供参考答案和解析。

题目：{question_text}

请按以下格式回复（严格遵守）：
答案：[提供完整参考答案]
解析：[提供答题要点和思路分析]""",

    "application": """你是一位学科老师。请为下面的应用题提供完整的解答过程和解析。

题目：{question_text}

请按以下格式回复（严格遵守）：
答案：[提供最终答案，包括数值和单位]
解析：[提供详细的解题步骤、公式推导和计算过程]""",
}

SYSTEM_PROMPT = "你是一位耐心、专业的中文学科老师。你总是提供准确、详细的答案解析。"


def _format_options(options: dict | None) -> str:
    if not options:
        return ""
    if isinstance(options, list):
        return "\n".join(f"{opt['label']}. {opt['text']}" for opt in options)
    return str(options)


def _parse_response(text: str) -> tuple[str, str]:
    answer_match = re.search(r"答案\s*[:：]\s*(.+?)(?=\n\s*解析|\Z)", text, re.DOTALL)
    expl_match = re.search(r"解析\s*[:：]\s*(.+)", text, re.DOTALL)
    answer = answer_match.group(1).strip() if answer_match else text[:200]
    explanation = expl_match.group(1).strip() if expl_match else None
    return answer, explanation


async def _generate_anthropic(question_text: str, options_text: str, question_type: str) -> str:
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    prompt = PROMPTS.get(question_type, PROMPTS["short_answer"]).format(
        question_text=question_text,
        options_text=options_text,
    )
    response = await client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


async def _generate_openai(question_text: str, options_text: str, question_type: str) -> str:
    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    prompt = PROMPTS.get(question_type, PROMPTS["short_answer"]).format(
        question_text=question_text,
        options_text=options_text,
    )
    response = await client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        max_tokens=2048,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content or ""


async def _generate_deepseek(question_text: str, options_text: str, question_type: str) -> str:
    return await _call_openai_compat(
        settings.DEEPSEEK_API_KEY, settings.DEEPSEEK_MODEL,
        "https://api.deepseek.com", question_text, options_text, question_type,
    )


async def _generate_qwen(question_text: str, options_text: str, question_type: str) -> str:
    return await _call_openai_compat(
        settings.QWEN_API_KEY, settings.QWEN_MODEL,
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
        question_text, options_text, question_type,
    )


async def _call_openai_compat(api_key: str, model: str, base_url: str,
                              question_text: str, options_text: str, question_type: str) -> str:
    client = AsyncOpenAI(api_key=api_key, base_url=base_url)
    prompt = PROMPTS.get(question_type, PROMPTS["short_answer"]).format(
        question_text=question_text,
        options_text=options_text,
    )
    response = await client.chat.completions.create(
        model=model, max_tokens=2048,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content or ""


GENERATORS = {
    "anthropic": _generate_anthropic,
    "openai": _generate_openai,
    "deepseek": _generate_deepseek,
    "qwen": _generate_qwen,
}

PROVIDER_KEYS = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "qwen": "QWEN_API_KEY",
}


def _get_api_key(provider: str) -> str | None:
    key = getattr(settings, PROVIDER_KEYS.get(provider, ""), "")
    return key if key else None


async def generate_answer(question: Question) -> tuple[str, str, str]:
    provider = settings.ACTIVE_PROVIDER
    api_key = _get_api_key(provider)

    if not api_key:
        names = {"anthropic": "Anthropic", "openai": "OpenAI", "deepseek": "DeepSeek"}
        provider_name = names.get(provider, provider)
        return (
            "ai_generated",
            f"请在设置中配置 {provider_name} 的 API Key 以启用 AI 答案生成",
            None,
        )

    generate_fn = GENERATORS.get(provider)
    if not generate_fn:
        return ("ai_generated", f"不支持的 AI 供应商: {provider}", None)

    try:
        content = await generate_fn(
            question_text=question.question_text,
            options_text=_format_options(question.options),
            question_type=question.question_type,
        )
        answer_text, explanation = _parse_response(content)
        return ("ai_generated", answer_text, explanation)
    except Exception as e:
        return ("ai_generated", f"AI 生成失败: {str(e)}", None)
