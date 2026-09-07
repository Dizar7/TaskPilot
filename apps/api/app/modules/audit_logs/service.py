from collections.abc import Sequence
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.audit_logs.model import AuditLog
from app.modules.audit_logs.repository import AuditLogRepository

# 주요 작업 이력 저장과 감사 로그 조회 관리
class AuditLogService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = AuditLogRepository(session)

    async def record(
        self,
        *,
        user_id: UUID | None,
        action: str,
        target_type: str,
        target_id: str | None,
        detail: str | None = None,
        commit: bool = True,
    ) -> AuditLog:
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
        )
        return await self.repository.create(audit_log, commit=commit)

    async def list_logs(self) -> Sequence[AuditLog]:
        return await self.repository.list_all()
