import asyncio
import json
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.modules.ai.parsers.request_draft_parser import parse_request_draft
from app.modules.ai.prompts.request_draft_prompt import REQUEST_DRAFT_PROMPT
from app.modules.ai.providers.gemini_provider import GeminiProvider, GeminiProviderError
from app.modules.ai.service import AiService
from app.tests.test_requests import auth_headers, register_and_login


def test_draft_prompt_requests_a_structured_body_without_inventing_facts() -> None:
    message = "신규 입사자용 모니터 10대, 대당 30만 원"
    prompt = REQUEST_DRAFT_PROMPT.format(message=message)
    for heading in ["요청 목적:", "상세 내용:", "예상 비용:", "요청 사항:", "확인 필요 사항:"]:
        assert heading in prompt
    assert "그대로 반복" in prompt
    assert "사실처럼 만들어내지 마세요" in prompt
    assert message in prompt
    example = prompt.split("예시 출력:\n", 1)[1].split("\n\n아래 사용자 입력", 1)[0]
    draft = parse_request_draft(example)
    assert draft.amount == Decimal("3000000")
    assert len(draft.content.splitlines()) == 4


@pytest.mark.parametrize("overrides", [{"title": " "}, {"amount": -1}])
def test_invalid_generated_draft_does_not_create_request(monkeypatch, overrides) -> None:
    async def fake_generate_text(self, prompt):
        return json.dumps({"requestType": "GENERAL", "title": "Test", "content": "Test content", **overrides})

    monkeypatch.setattr(GeminiProvider, "generate_text", fake_generate_text)
    with TestClient(app) as client:
        token = register_and_login(client, "EMPLOYEE")
        response = client.post("/api/ai/request-draft", headers=auth_headers(token), json={"message": "test"})
        assert response.status_code == 422
        assert client.get("/api/requests", headers=auth_headers(token)).json() == []


def test_request_draft_requires_login() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/ai/request-draft",
            json={"message": "노트북 거치대 구매 신청하고 싶어."},
        )
        assert response.status_code == 401


def test_request_draft_rejects_empty_message() -> None:
    with TestClient(app) as client:
        token = register_and_login(client, "EMPLOYEE")
        response = client.post(
            "/api/ai/request-draft",
            headers=auth_headers(token),
            json={"message": " \n\t "},
        )
        assert response.status_code == 400


def test_request_draft_maps_provider_failure_to_bad_gateway() -> None:
    class FailingProvider(GeminiProvider):
        async def generate_text(self, prompt: str) -> str:
            raise GeminiProviderError("provider unavailable")

    class FakeAuditLogService:
        async def record(self, **kwargs) -> None:
            return None

    service = AiService(provider=FailingProvider(api_key="test-key"))
    service.audit_log_service = FakeAuditLogService()
    service.work_request_repository = object()
    current_user = type("CurrentUser", (), {"id": uuid4()})()

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(service.create_request_draft("노트북 구매 신청", current_user))

    assert exc_info.value.status_code == 502


def test_request_draft_creates_ai_generated_work_request(monkeypatch) -> None:
    async def fake_generate_text(self: GeminiProvider, prompt: str) -> str:
        assert "JSON" in prompt
        assert "PURCHASE" in prompt
        return """
        {
          "requestType": "PURCHASE",
          "title": "노트북 거치대 구매 신청",
          "content": "업무 환경 개선을 위해 노트북 거치대 구매를 요청합니다.",
          "amount": 50000
        }
        """

    monkeypatch.setattr(GeminiProvider, "generate_text", fake_generate_text)

    with TestClient(app) as client:
        token = register_and_login(client, "EMPLOYEE")
        me_response = client.get("/api/auth/me", headers=auth_headers(token))
        assert me_response.status_code == 200
        current_user_id = me_response.json()["id"]

        response = client.post(
            "/api/ai/request-draft",
            headers=auth_headers(token),
            json={"message": "노트북 거치대 구매 신청하고 싶어. 금액은 5만 원 정도야."},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["requestType"] == "PURCHASE"
        assert body["title"] == "노트북 거치대 구매 신청"
        assert body["content"] == "업무 환경 개선을 위해 노트북 거치대 구매를 요청합니다."
        assert Decimal(str(body["amount"])) == Decimal("50000")
        assert body["status"] == "DRAFT"
        assert body["aiGenerated"] is True
        assert body["requesterId"] == current_user_id

        requests_response = client.get("/api/requests", headers=auth_headers(token))
        assert requests_response.status_code == 200
        assert body["id"] in {item["id"] for item in requests_response.json()}

        audit_response = client.get("/api/audit-logs", headers=auth_headers(token))
        assert audit_response.status_code == 403

        admin_token = register_and_login(client, "ADMIN")
        admin_audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert admin_audit_response.status_code == 200
        actions = {item["action"] for item in admin_audit_response.json()}
        assert "AI_REQUEST_DRAFT_CREATED" in actions


def test_request_draft_handles_invalid_ai_json(monkeypatch) -> None:
    async def fake_generate_text(self: GeminiProvider, prompt: str) -> str:
        return "업무 요청 초안입니다."

    monkeypatch.setattr(GeminiProvider, "generate_text", fake_generate_text)

    with TestClient(app) as client:
        token = register_and_login(client, "EMPLOYEE")
        response = client.post(
            "/api/ai/request-draft",
            headers=auth_headers(token),
            json={"message": "장비 지원 문의"},
        )
        assert response.status_code == 422

        admin_token = register_and_login(client, "ADMIN")
        audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert audit_response.status_code == 200
        actions = {item["action"] for item in audit_response.json()}
        assert "AI_REQUEST_DRAFT_FAILED" in actions
