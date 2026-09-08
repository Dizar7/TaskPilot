import json
import httpx
import pytest
from pydantic import ValidationError
from app.modules.ai.parsers.request_draft_parser import parse_request_draft
from app.modules.ai.providers.gemini_provider import GeminiProvider, GeminiProviderError

HTTPX_ASYNC_CLIENT = httpx.AsyncClient


@pytest.mark.parametrize("field,value", [
    ("title", "   "), ("title", "x" * 201), ("content", "\n\t"),
    ("amount", -1), ("amount", "NaN"), ("amount", "Infinity"),
    ("amount", "10000000000"), ("amount", "0.001"),
])
def test_draft_rejects_values_that_cannot_be_saved(field, value) -> None:
    payload = {"requestType": "PURCHASE", "title": "Monitor", "content": "Buy monitors", "amount": 3000000}
    payload[field] = value
    with pytest.raises(ValidationError):
        parse_request_draft(json.dumps(payload))


def test_draft_preserves_formatted_body_and_normalizes_outer_whitespace() -> None:
    draft = parse_request_draft(json.dumps({
        "requestType": "PURCHASE", "title": " Monitor request ",
        "content": " Request purpose: onboarding\nItems: 10 monitors\nBudget: 3000000 KRW ",
        "amount": 3000000,
    }))
    assert draft.title == "Monitor request"
    assert draft.content == "Request purpose: onboarding\nItems: 10 monitors\nBudget: 3000000 KRW"


def mock_response(monkeypatch, body: str) -> None:
    transport = httpx.MockTransport(lambda request: httpx.Response(200, text=body))
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: HTTPX_ASYNC_CLIENT(transport=transport, **kwargs))


@pytest.mark.parametrize("body", [
    "not JSON", "null", "[]", '{"candidates": [null]}',
    '{"candidates": [{"content": null}]}',
    '{"candidates": [{"content": {"parts": [null]}}]}',
    '{"candidates": [{"content": {"parts": [{"text": "  "}]}}]}',
])
async def test_malformed_gemini_text_is_a_provider_error(monkeypatch, body) -> None:
    mock_response(monkeypatch, body)
    with pytest.raises(GeminiProviderError):
        await GeminiProvider(api_key="test-only-key").generate_text("test prompt")


@pytest.mark.parametrize("body", [
    "not JSON", "null", "[]", '{"embedding": null}',
    '{"embedding": {"values": []}}', '{"embedding": {"values": [true]}}',
    '{"embedding": {"values": [NaN]}}', '{"embedding": {"values": [Infinity]}}',
])
async def test_invalid_gemini_vectors_are_provider_errors(monkeypatch, body) -> None:
    mock_response(monkeypatch, body)
    with pytest.raises(GeminiProviderError):
        await GeminiProvider(api_key="test-only-key").generate_embedding("test text")


async def test_valid_gemini_text_and_vectors(monkeypatch) -> None:
    mock_response(monkeypatch, '{"candidates": [{"content": {"parts": [{"text": "A"}, {"text": "B"}]}}]}')
    assert await GeminiProvider(api_key="test-only-key").generate_text("test") == "A\nB"
    mock_response(monkeypatch, '{"embedding": {"values": [0.1, 1, -0.2]}}')
    assert await GeminiProvider(api_key="test-only-key").generate_embedding("test") == [0.1, 1.0, -0.2]


async def test_valid_gemini_batch_vectors(monkeypatch) -> None:
    captured_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_requests.append(request)
        return httpx.Response(
            200,
            text='{"embeddings": [{"values": [0.1, 1]}, {"values": [-0.2, 0.3]}]}',
        )

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: HTTPX_ASYNC_CLIENT(transport=transport, **kwargs),
    )
    result = await GeminiProvider(api_key="test-only-key").generate_embeddings(["first", "second"])

    assert result == [[0.1, 1.0], [-0.2, 0.3]]
    assert len(captured_requests) == 1
    request = captured_requests[0]
    assert request.url.path.endswith("/models/gemini-embedding-001:batchEmbedContents")
    payload = json.loads(request.content)
    assert [item["content"]["parts"][0]["text"] for item in payload["requests"]] == [
        "first",
        "second",
    ]
    assert {item["model"] for item in payload["requests"]} == {"models/gemini-embedding-001"}


async def test_gemini_batch_rejects_missing_vectors(monkeypatch) -> None:
    mock_response(monkeypatch, '{"embeddings": [{"values": [0.1]}]}')
    with pytest.raises(GeminiProviderError):
        await GeminiProvider(api_key="test-only-key").generate_embeddings(["first", "second"])
