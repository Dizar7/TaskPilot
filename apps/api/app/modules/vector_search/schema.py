from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.modules.requests.schema import CamelModel


class DocumentChunkRead(CamelModel):
    id: UUID
    document_id: UUID
    chunk_index: int
    content: str
    embedding_vector: list[float] | None
    created_at: datetime


class SearchResult(BaseModel):
    document_id: UUID
    document_title: str
    chunk_id: UUID
    chunk_index: int
    content: str
    distance: float
