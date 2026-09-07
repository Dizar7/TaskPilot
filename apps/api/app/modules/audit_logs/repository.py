from collections.abc import Sequence
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.audit_logs.model import AuditLog


class AuditLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, audit_log: AuditLog, *, commit: bool = True) -> AuditLog:
        self.session.add(audit_log)
        if commit:
            await self.session.commit()
            await self.session.refresh(audit_log)
        return audit_log

    async def list_all(self) -> Sequence[AuditLog]:
        result = await self.session.execute(
            select(AuditLog).order_by(AuditLog.created_at.desc()),
        )
        return result.scalars().all()
