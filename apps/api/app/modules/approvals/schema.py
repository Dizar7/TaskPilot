from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.common.enums import RequestStatus
from app.modules.requests.schema import to_camel


class ApprovalDecision(BaseModel):
    comment: str | None = Field(default=None, max_length=2000)


class ApprovalRead(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        from_attributes=True,
        populate_by_name=True,
    )

    id: UUID
    work_request_id: UUID
    approver_id: UUID
    status: RequestStatus
    comment: str | None
    created_at: datetime
