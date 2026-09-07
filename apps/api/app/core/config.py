from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# 환경변수와 애플리케이션 설정 관리
class Settings(BaseSettings):
    project_name: str = "TaskPilot"
    api_prefix: str = "/api"
    database_url: str = "postgresql+asyncpg://taskpilot:taskpilot@postgres:5432/taskpilot"
    redis_url: str = "redis://redis:6379/0"
    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"
    rag_top_k: int = 5
    rag_max_distance: float = 0.35
    cors_origins: str | list[str] = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """쉼표로 구분한 환경변수 값을 FastAPI가 요구하는 목록으로 변환"""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


settings = Settings()
