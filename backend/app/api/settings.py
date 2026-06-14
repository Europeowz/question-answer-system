import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..core.config import settings as app_settings

router = APIRouter(prefix="/settings", tags=["settings"])

PROVIDERS = [
    {"id": "anthropic", "name": "Anthropic Claude", "key_field": "ANTHROPIC_API_KEY",
     "model_field": "ANTHROPIC_MODEL", "has_vision": True},
    {"id": "openai", "name": "OpenAI GPT", "key_field": "OPENAI_API_KEY",
     "model_field": "OPENAI_MODEL", "has_vision": True},
    {"id": "deepseek", "name": "DeepSeek", "key_field": "DEEPSEEK_API_KEY",
     "model_field": "DEEPSEEK_MODEL", "has_vision": False},
    {"id": "qwen", "name": "通义千问", "key_field": "QWEN_API_KEY",
     "model_field": "QWEN_MODEL", "has_vision": True,
     "vision_model": "QWEN_VISION_MODEL"},
]


class ApiKeySet(BaseModel):
    provider: str
    api_key: str
    is_vision: bool = False


class ActiveProviderSet(BaseModel):
    provider: str


class ProviderStatus(BaseModel):
    id: str
    name: str
    configured: bool
    masked_key: str
    has_vision: bool


class SettingsStatus(BaseModel):
    providers: list[ProviderStatus]
    active_provider: str
    vision_provider: str


def _get_env_path() -> Path:
    return Path(__file__).resolve().parent.parent.parent / ".env"


def _mask_key(key: str) -> str:
    if not key:
        return ""
    if len(key) > 10:
        return key[:6] + "..." + key[-4:]
    return "***"


def _find_provider(provider_id: str) -> dict:
    p = next((p for p in PROVIDERS if p["id"] == provider_id), None)
    if not p:
        raise HTTPException(400, f"不支持的供应商: {provider_id}")
    return p


@router.get("", response_model=SettingsStatus)
async def get_settings():
    providers = []
    for p in PROVIDERS:
        key = getattr(app_settings, p["key_field"], "")
        providers.append(ProviderStatus(
            id=p["id"],
            name=p["name"],
            configured=bool(key),
            masked_key=_mask_key(key),
            has_vision=p["has_vision"],
        ))
    return SettingsStatus(
        providers=providers,
        active_provider=app_settings.ACTIVE_PROVIDER,
        vision_provider=app_settings.VISION_PROVIDER,
    )


@router.post("/apikey")
async def set_api_key(body: ApiKeySet):
    provider = body.provider.strip()
    key = body.api_key.strip()
    if not key:
        raise HTTPException(400, "API Key 不能为空")

    p = _find_provider(provider)
    field = p["key_field"]
    setattr(app_settings, field, key)
    _update_env_field(_get_env_path(), field, key)
    os.environ[field] = key

    return {"data": {"configured": True, "provider": provider}}


@router.post("/provider")
async def set_active_provider(body: ActiveProviderSet):
    provider = body.provider.strip()
    _find_provider(provider)
    app_settings.ACTIVE_PROVIDER = provider
    _update_env_field(_get_env_path(), "ACTIVE_PROVIDER", provider)
    return {"data": {"active_provider": provider}}


@router.post("/vision-provider")
async def set_vision_provider(body: ActiveProviderSet):
    provider = body.provider.strip()
    p = _find_provider(provider)
    if not p["has_vision"]:
        raise HTTPException(400, f"{p['name']} 不支持图片识别，请选择千问、Claude 或 GPT")
    app_settings.VISION_PROVIDER = provider
    _update_env_field(_get_env_path(), "VISION_PROVIDER", provider)
    return {"data": {"vision_provider": provider}}


def _update_env_field(env_path: Path, field: str, value: str):
    if env_path.exists():
        content = env_path.read_text(encoding="utf-8")
        lines = content.split("\n")
        new_lines = []
        found = False
        for line in lines:
            if line.startswith(f"{field}="):
                new_lines.append(f"{field}={value}")
                found = True
            else:
                new_lines.append(line)
        if not found:
            new_lines.append(f"{field}={value}")
        env_path.write_text("\n".join(new_lines), encoding="utf-8")
    else:
        env_path.write_text(f"{field}={value}\n", encoding="utf-8")
