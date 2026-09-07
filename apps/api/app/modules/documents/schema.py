from datetime import datetime
from uuid import UUID

from app.common.enums import EmbeddingStatus
from app.modules.requests.schema import CamelModel


class DocumentRead(CamelModel):
    id: UUID
    title: str
    file_name: str
    content: str
    uploaded_by: UUID
    embedding_status: EmbeddingStatus
    created_at: datetime
    updated_at: datetime
