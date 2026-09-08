from datetime import datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from app.common.enums import RequestStatus, RequestType

# 업무 요청 입출력 형식
def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(word.capitalize() for word in rest)


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        from_attributes=True,
        populate_by_name=True,
    )


class WorkRequestCreate(CamelModel):
    request_type: RequestType
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)


class WorkRequestUpdate(CamelModel):
    request_type: RequestType | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1)
    amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)


class WorkRequestRead(CamelModel):
    id: UUID
    requester_id: UUID
    request_type: RequestType
    title: str
    content: str
    amount: Decimal | None
    status: RequestStatus
    ai_generated: bool
    created_at: datetime
    updated_at: datetime
