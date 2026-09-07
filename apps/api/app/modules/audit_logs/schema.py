from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.modules.requests.schema import to_camel


class AuditLogRead(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        from_attributes=True,
        populate_by_name=True,
    )

    id: UUID
    user_id: UUID | None
    action: str
    target_type: str
    target_id: str | None
    detail: str | None
    created_at: datetime
