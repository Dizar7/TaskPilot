from uuid import UUID

from pydantic import ConfigDict, Field

from app.modules.requests.schema import CamelModel, WorkRequestCreate


class AiAskRequest(CamelModel):
    question: str = Field(min_length=1)


class RagReference(CamelModel):
    document_id: UUID
    document_title: str
    chunk_id: UUID
    chunk_index: int
    content_preview: str


class AiAskResponse(CamelModel):
    answer: str
    references: list[RagReference]


class RequestDraftRequest(CamelModel):
    message: str = Field(min_length=1)


class RequestDraftResponse(WorkRequestCreate):
    model_config = ConfigDict(str_strip_whitespace=True)
