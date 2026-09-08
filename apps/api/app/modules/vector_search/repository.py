from collections.abc import Sequence
from uuid import UUID
from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.vector_search.model import DocumentChunk
from app.modules.vector_search.schema import SearchResult

# 문서 조각 저장과 pgvector 유사도 검색 쿼리 관리
class DocumentChunkRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_by_document_id(self, document_id: UUID) -> Sequence[DocumentChunk]:
        result = await self.session.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc()),
        )
        return result.scalars().all()

    async def replace_for_document(self, document_id: UUID, contents: Sequence[str]) -> Sequence[DocumentChunk]:
        await self.session.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
        chunks = [
            DocumentChunk(document_id=document_id, chunk_index=index, content=content)
            for index, content in enumerate(contents)
        ]
        self.session.add_all(chunks)
        await self.session.commit()
        for chunk in chunks:
            await self.session.refresh(chunk)
        return chunks

    async def save_embeddings(
        self,
        chunks: Sequence[DocumentChunk],
        embeddings: Sequence[list[float]],
        *,
        commit: bool = True,
    ) -> Sequence[DocumentChunk]:
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            chunk.embedding_vector = embedding
            self.session.add(chunk)

        if commit:
            await self.session.commit()
            for chunk in chunks:
                await self.session.refresh(chunk)
        return chunks


class VectorSearchRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def search_similar_chunks(
        self,
        query_embedding: Sequence[float],
        *,
        top_k: int,
        max_distance: float,
    ) -> list[SearchResult]:
        # `<=>`는 pgvector의 코사인 거리 연산자이며, 값은 바인딩해 SQL과 분리
        query_vector = "[" + ",".join(str(float(item)) for item in query_embedding) + "]"
        result = await self.session.execute(
            text(
                """
                SELECT
                    document_chunks.id AS chunk_id,
                    document_chunks.document_id AS document_id,
                    documents.title AS document_title,
                    document_chunks.chunk_index AS chunk_index,
                    document_chunks.content AS content,
                    document_chunks.embedding_vector <=> CAST(:query_vector AS vector) AS distance
                FROM document_chunks
                JOIN documents ON documents.id = document_chunks.document_id
                WHERE document_chunks.embedding_vector IS NOT NULL
                    AND document_chunks.embedding_vector <=> CAST(:query_vector AS vector) <= :max_distance
                ORDER BY distance ASC, document_chunks.created_at DESC
                LIMIT :top_k
                """
            ),
            {"query_vector": query_vector, "top_k": top_k, "max_distance": max_distance},
        )
        return [
            SearchResult(
                document_id=row.document_id,
                document_title=row.document_title,
                chunk_id=row.chunk_id,
                chunk_index=row.chunk_index,
                content=row.content,
                distance=float(row.distance),
            )
            for row in result
        ]
