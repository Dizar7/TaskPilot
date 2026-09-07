import asyncio
from uuid import uuid4
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from app.db.session import async_session_maker
from app.main import app
from app.modules.ai.model import AiQuestionHistory
from app.modules.ai.providers.gemini_provider import GeminiProvider, GeminiProviderError
from app.modules.ai.service import AiService
from app.modules.vector_search.schema import SearchResult
from app.tests.test_documents import upload_document
from app.tests.test_requests import auth_headers, register_and_login


async def count_ai_question_histories() -> int:
    async with async_session_maker() as session:
        result = await session.execute(select(func.count()).select_from(AiQuestionHistory))
        return result.scalar_one()


def test_ai_ask_requires_login() -> None:
    with TestClient(app) as client:
        response = client.post("/api/ai/ask", json={"question": "장비 구매 기준은?"})
        assert response.status_code == 401


def test_ai_ask_maps_provider_failure_to_bad_gateway() -> None:
    class FailingProvider(GeminiProvider):
        async def generate_text(self, prompt: str) -> str:
            raise GeminiProviderError("provider unavailable")

    class FakeVectorSearchService:
        async def embed_question(self, question: str) -> list[float]:
            return [1.0]

        async def search_similar_chunks(
            self,
            embedding: list[float],
            *,
            top_k: int,
            max_distance: float,
        ) -> list[SearchResult]:
            return [
                SearchResult(
                    document_id=uuid4(),
                    document_title="장비 구매 규정",
                    chunk_id=uuid4(),
                    chunk_index=0,
                    content="장비 구매는 승인된 예산 안에서 처리합니다.",
                    distance=0.1,
                )
            ]

    class FakeHistoryRepository:
        async def create(self, history: AiQuestionHistory) -> AiQuestionHistory:
            return history

    class FakeAuditLogService:
        async def record(self, **kwargs) -> None:
            return None

    service = AiService(provider=FailingProvider(api_key="test-key"))
    service.vector_search_service = FakeVectorSearchService()
    service.history_repository = FakeHistoryRepository()
    service.audit_log_service = FakeAuditLogService()
    current_user = type("CurrentUser", (), {"id": uuid4()})()

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(service.ask("장비 구매 기준은?", current_user))

    assert exc_info.value.status_code == 502


def test_ai_ask_rejects_empty_question() -> None:
    with TestClient(app) as client:
        token = register_and_login(client, "EMPLOYEE")
        response = client.post(
            "/api/ai/ask",
            headers=auth_headers(token),
            json={"question": " \n\t "},
        )
        assert response.status_code == 400


def test_ai_ask_returns_guidance_when_no_embedded_chunks(monkeypatch) -> None:
    async def fake_generate_embedding(self: GeminiProvider, text: str) -> list[float]:
        return [0.0, 0.0, 1.0]

    monkeypatch.setattr(GeminiProvider, "generate_embedding", fake_generate_embedding)

    with TestClient(app) as client:
        before_count = asyncio.run(count_ai_question_histories())
        token = register_and_login(client, "EMPLOYEE")
        response = client.post(
            "/api/ai/ask",
            headers=auth_headers(token),
            json={"question": "등록된 규정이 있나요?"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["references"] == []
        assert "문서 근거를 찾지 못했습니다" in body["answer"]
        assert "질문과 관련된" in body["answer"]
        assert asyncio.run(count_ai_question_histories()) == before_count + 1


def test_ai_ask_generates_rag_answer_and_history(monkeypatch) -> None:
    generated_prompts: list[str] = []

    async def fake_generate_embedding(self: GeminiProvider, text: str) -> list[float]:
        if "휴가" in text:
            return [0.0, 1.0, 0.0]
        return [1.0, 0.0, 0.0]

    async def fake_generate_embeddings(
        self: GeminiProvider,
        texts: list[str],
    ) -> list[list[float]]:
        return [await fake_generate_embedding(self, text) for text in texts]

    async def fake_generate_text(self: GeminiProvider, prompt: str) -> str:
        generated_prompts.append(prompt)
        assert "장비 구매 규정" in prompt
        assert "제공된 사내 문서 context" in prompt
        return "장비 구매는 승인된 예산 범위에서 지원됩니다."

    monkeypatch.setattr(GeminiProvider, "generate_embedding", fake_generate_embedding)
    monkeypatch.setattr(GeminiProvider, "generate_embeddings", fake_generate_embeddings)
    monkeypatch.setattr(GeminiProvider, "generate_text", fake_generate_text)

    with TestClient(app) as client:
        before_count = asyncio.run(count_ai_question_histories())
        admin_token = register_and_login(client, "ADMIN")
        employee_token = register_and_login(client, "EMPLOYEE")
        equipment_document = upload_document(
            client,
            admin_token,
            title="장비 구매 규정",
            file_name="equipment.md",
            content=("장비 구매 규정입니다. 승인된 예산 범위에서 지원됩니다.\n\n" * 80).encode(),
        ).json()
        vacation_document = upload_document(
            client,
            admin_token,
            title="휴가 규정",
            file_name="vacation.md",
            content=("휴가 신청은 사전 승인 후 사용할 수 있습니다.\n\n" * 80).encode(),
        ).json()

        for document in [equipment_document, vacation_document]:
            chunk_response = client.post(
                f"/api/documents/{document['id']}/chunks",
                headers=auth_headers(admin_token),
            )
            assert chunk_response.status_code == 201
            embedding_response = client.post(
                f"/api/documents/{document['id']}/embeddings",
                headers=auth_headers(admin_token),
            )
            assert embedding_response.status_code == 200

        response = client.post(
            "/api/ai/ask",
            headers=auth_headers(employee_token),
            json={"question": "장비 구매는 얼마까지 지원되나요?"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["answer"] == "장비 구매는 승인된 예산 범위에서 지원됩니다."
        assert body["references"]
        assert body["references"][0]["documentId"] == equipment_document["id"]
        assert body["references"][0]["documentTitle"] == "장비 구매 규정"
        assert "장비 구매 규정" in body["references"][0]["contentPreview"]
        assert generated_prompts
        assert asyncio.run(count_ai_question_histories()) == before_count + 1

        audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert audit_response.status_code == 200
        actions = {item["action"] for item in audit_response.json()}
        assert "RAG_ANSWER_GENERATED" in actions
