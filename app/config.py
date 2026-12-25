from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_env: str = "development"
    database_url: str = "sqlite:///./ai_interviewer.db"
    groq_api_key: str = ""
    groq_model: str = "qwen/qwen3.8-27b"
    beyond_presence_api_key: str = ""
    beyond_presence_base_url: str = ""
    beyond_presence_agent_id: str = ""
    max_resume_size_mb: int = 5
    interview_question_count: int = 3
    cors_origins: str = "http://127.0.0.1:8000,http://localhost:8000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
