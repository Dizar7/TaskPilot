import math
from collections.abc import Sequence
from typing import Any
import httpx
from app.core.config import settings

# Gemini API 텍스트 생성과 임베딩 요청 처리
class GeminiProviderError(RuntimeError):
    pass


class GeminiProvider:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        embedding_model: str | None = None,
    ) -> None:
        self.api_key = api_key or settings.gemini_api_key
        self.model = model or settings.gemini_model
        self.embedding_model = embedding_model or settings.gemini_embedding_model

    async def generate_text(self, prompt: str) -> str:
        """프롬프트를 전송하고 첫 번째 후보의 유효한 텍스트만 반환"""
        if not self.api_key:
            raise GeminiProviderError("GEMINI_API_KEY is not configured.")

        model_name = self.model.removeprefix("models/")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise GeminiProviderError("Gemini text generation request failed.") from exc

        data = read_response_object(response)
        candidates = data.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            raise GeminiProviderError("Gemini text generation response is empty.")

        candidate = candidates[0]
        content = candidate.get("content") if isinstance(candidate, dict) else None
        parts = content.get("parts") if isinstance(content, dict) else None
        if not isinstance(parts, list) or any(not isinstance(part, dict) for part in parts):
            raise GeminiProviderError("Gemini text generation response is invalid.")
        texts = [part["text"] for part in parts if isinstance(part.get("text"), str)]
        answer = "\n".join(text for text in texts if text).strip()
        if not answer:
            raise GeminiProviderError("Gemini text generation response is invalid.")
        return answer

    async def generate_embedding(self, text: str) -> list[float]:
        """문장을 벡터로 변환하고 숫자·유한값 여부까지 검증"""
        if not self.api_key:
            raise GeminiProviderError("GEMINI_API_KEY is not configured.")

        model_name = self.embedding_model.removeprefix("models/")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:embedContent"
        payload = {
            "model": f"models/{model_name}",
            "content": {"parts": [{"text": text}]},
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise GeminiProviderError("Gemini embedding request failed.") from exc

        data = read_response_object(response)
        return read_embedding_values(data.get("embedding"))

    async def generate_embeddings(self, texts: Sequence[str]) -> list[list[float]]:
        """여러 문서 조각을 한 요청으로 전송하고 입력 순서대로 벡터를 반환"""
        if not texts:
            return []
        if not self.api_key:
            raise GeminiProviderError("GEMINI_API_KEY is not configured.")

        model_name = self.embedding_model.removeprefix("models/")
        model_path = f"models/{model_name}"
        url = f"https://generativelanguage.googleapis.com/v1beta/{model_path}:batchEmbedContents"
        payload = {
            "requests": [
                {
                    "model": model_path,
                    "content": {"parts": [{"text": text}]},
                }
                for text in texts
            ]
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise GeminiProviderError("Gemini batch embedding request failed.") from exc

        data = read_response_object(response)
        embeddings = data.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise GeminiProviderError("Gemini batch embedding response is invalid.")
        return [read_embedding_values(embedding) for embedding in embeddings]


def read_response_object(response: httpx.Response) -> dict[str, Any]:
    """Gemini 응답이 JSON 객체라는 공통 전제를 한 곳에서 검증"""
    try:
        data = response.json()
    except ValueError as exc:
        raise GeminiProviderError("Gemini response is not valid JSON.") from exc
    if not isinstance(data, dict):
        raise GeminiProviderError("Gemini response must be a JSON object.")
    return data


def read_embedding_values(embedding: object) -> list[float]:
    """단일·배치 응답에서 공통으로 사용하는 임베딩 숫자 검증 수행"""
    values = embedding.get("values") if isinstance(embedding, dict) else None
    if not isinstance(values, list) or not values or not all(
        type(value) in (int, float) and math.isfinite(value) for value in values
    ):
        raise GeminiProviderError("Gemini embedding response is invalid.")
    return [float(value) for value in values]
