import os

import pytest
import pytest_asyncio
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine


class TestDatabaseSettings(BaseSettings):
    test_database_url: str = (
        "postgresql+asyncpg://taskpilot:taskpilot@localhost:5434/taskpilot_test"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


test_database_url = TestDatabaseSettings().test_database_url
if make_url(test_database_url).database != "taskpilot_test":
    raise pytest.UsageError("TEST_DATABASE_URL must target the taskpilot_test database")

os.environ["DATABASE_URL"] = test_database_url

_TRUNCATE_TABLES = """
TRUNCATE TABLE
    ai_question_histories,
    audit_logs,
    approvals,
    document_chunks,
    documents,
    work_requests,
    users
RESTART IDENTITY CASCADE
"""


async def _truncate_test_tables() -> None:
    engine = create_async_engine(test_database_url)
    try:
        async with engine.begin() as connection:
            await connection.execute(text(_TRUNCATE_TABLES))
    finally:
        await engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def clean_test_database():
    await _truncate_test_tables()
    yield
    await _truncate_test_tables()
