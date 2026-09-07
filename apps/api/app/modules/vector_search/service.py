import re
from collections.abc import Sequence
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.common.enums import EmbeddingStatus
from app.modules.ai.providers.gemini_provider import GeminiProvider
from app.modules.audit_logs.service import AuditLogService
from app.modules.documents.model import Document
from app.modules.documents.repository import DocumentRepository
from app.modules.users.model import User
from app.modules.vector_search.model import DocumentChunk
from app.modules.vector_search.repository import DocumentChunkRepository, VectorSearchRepository
from app.modules.vector_search.schema import SearchResult

DEFAULT_CHUNK_SIZE = 900
DEFAULT_CHUNK_OVERLAP = 120

# 문서 분할, 임베딩 생성과 벡터 검색 흐름 관리
class DocumentChunkService:
    def __init__(self, session: AsyncSession) -> None:
        self.document_repository = DocumentRepository(session)
        self.chunk_repository = DocumentChunkRepository(session)
        self.audit_log_service = AuditLogService(session)

    async def create_chunks(self, document_id: UUID, current_user: User) -> Sequence[DocumentChunk]:
        document = await self.document_repository.get_by_id(document_id)
        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="문서를 찾을 수 없습니다.",
            )

        chunk_contents = split_text_into_chunks(document.content)
        if not chunk_contents:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="내용이 없는 문서는 chunk를 생성할 수 없습니다.",
            )

        # 문서 조각을 다시 만들면 기존 벡터가 사라지므로 검색 준비 상태도 함께 초기화
        await self.document_repository.update_embedding_status(document, EmbeddingStatus.PENDING, commit=False)
        chunks = await self.chunk_repository.replace_for_document(document.id, chunk_contents)
        await self.audit_log_service.record(
            user_id=current_user.id,
            action="DOCUMENT_CHUNKED",
            target_type="document",
            target_id=str(document.id),
            detail=f"{len(chunks)} chunks",
        )
        return chunks

    async def list_chunks(self, document_id: UUID) -> Sequence[DocumentChunk]:
        document = await self.document_repository.get_by_id(document_id)
        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="문서를 찾을 수 없습니다.",
            )
        return await self.chunk_repository.list_by_document_id(document_id)


class DocumentEmbeddingService:
    """모든 문서 조각의 임베딩과 문서 처리 상태를 하나의 트랜잭션으로 저장"""

    def __init__(self, session: AsyncSession, provider: GeminiProvider | None = None) -> None:
        self.session = session
        self.document_repository = DocumentRepository(session)
        self.chunk_repository = DocumentChunkRepository(session)
        self.audit_log_service = AuditLogService(session)
        self.provider = provider or GeminiProvider()

    async def generate_embeddings(self, document_id: UUID, current_user: User) -> Document:
        current_user_id = current_user.id
        document = await self.document_repository.get_by_id(document_id)
        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="문서를 찾을 수 없습니다.",
            )

        chunks = await self.chunk_repository.list_by_document_id(document_id)
        if not chunks:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="문서 chunk가 먼저 생성되어야 합니다.",
            )

        # 일부 조각만 저장되지 않도록 벡터와 완료 상태를 마지막에 한 번에 커밋
        try:
            embeddings = await self.provider.generate_embeddings([chunk.content for chunk in chunks])
            await self.chunk_repository.save_embeddings(chunks, embeddings, commit=False)
            await self.document_repository.update_embedding_status(
                document,
                EmbeddingStatus.COMPLETED,
                commit=False,
            )
            await self.session.commit()
            await self.session.refresh(document)
        except Exception as exc:
            await self.session.rollback()
            failed_document = await self.document_repository.get_by_id(document_id)
            if failed_document is not None:
                await self.document_repository.update_embedding_status(
                    failed_document,
                    EmbeddingStatus.FAILED,
                )
            await self.audit_log_service.record(
                user_id=current_user_id,
                action="DOCUMENT_EMBEDDING_FAILED",
                target_type="document",
                target_id=str(document_id),
                detail=exc.__class__.__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="문서 embedding 생성에 실패했습니다.",
            ) from exc

        await self.audit_log_service.record(
            user_id=current_user_id,
            action="DOCUMENT_EMBEDDED",
            target_type="document",
            target_id=str(document.id),
            detail=f"{len(chunks)} chunks",
        )
        return document


def split_text_into_chunks(
    content: str,
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """문단 경계를 우선 보존하고 일부 문맥을 겹치게 하여 원문을 분할"""
    text = "\n\n".join(part.strip() for part in re.split(r"\n\s*\n", content.strip()) if part.strip())
    if not text:
        return []

    chunks: list[str] = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)
        if end < text_length:
            paragraph_boundary = text.rfind("\n\n", start + chunk_size // 2, end)
            if paragraph_boundary > start:
                end = paragraph_boundary

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = max(end - overlap, 0)
        if next_start <= start:
            next_start = end
        start = next_start

    return chunks


class VectorSearchService:
    """질문 임베딩 생성과 pgvector 검색을 연결"""

    def __init__(self, session: AsyncSession, provider: GeminiProvider | None = None) -> None:
        self.provider = provider or GeminiProvider()
        self.repository = VectorSearchRepository(session)

    async def embed_question(self, question: str) -> list[float]:
        return await self.provider.generate_embedding(question)

    async def search_similar_chunks(
        self,
        embedding: list[float],
        *,
        top_k: int,
        max_distance: float,
    ) -> list[SearchResult]:
        return await self.repository.search_similar_chunks(
            embedding,
            top_k=top_k,
            max_distance=max_distance,
        )
