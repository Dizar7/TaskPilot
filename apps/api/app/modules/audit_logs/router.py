from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import Role
from app.core.dependencies import get_db_session
from app.modules.audit_logs.schema import AuditLogRead
from app.modules.audit_logs.service import AuditLogService
from app.modules.auth.dependencies import require_roles
from app.modules.users.model import User

router = APIRouter(prefix="/audit-logs", tags=["audit_logs"])


@router.get("", response_model=list[AuditLogRead], response_model_by_alias=True)
async def list_audit_logs(
    current_user: User = Depends(require_roles(Role.ADMIN)),
    session: AsyncSession = Depends(get_db_session),
):
    return await AuditLogService(session).list_logs()
