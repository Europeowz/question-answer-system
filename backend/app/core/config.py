from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE_MB: int = 50

    # Active provider for text tasks (question classification, answer generation)
    ACTIVE_PROVIDER: str = "deepseek"  # anthropic | openai | deepseek | qwen
    # Vision provider for image recognition (PDF images, diagrams)
    VISION_PROVIDER: str = "qwen"      # qwen | anthropic | openai

    # Provider API keys
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    QWEN_API_KEY: str = ""

    # Provider models
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"
    OPENAI_MODEL: str = "gpt-4o"
    DEEPSEEK_MODEL: str = "deepseek-v4-flash"
    QWEN_MODEL: str = "qwen3.6-plus"
    QWEN_VISION_MODEL: str = "qwen3-vl-plus"

    class Config:
        env_file = ".env"


settings = Settings()
