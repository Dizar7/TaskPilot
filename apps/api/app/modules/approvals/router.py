from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.common.enums import Role
from app.core.dependencies import get_db_session
from app.modules.approvals.service import ApprovalService
from app.modules.auth.dependencies import require_roles
from app.modules.requests.schema import WorkRequestRead
from app.modules.users.model import User

# 승인 대기 목록 API
router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("/pending", response_model=list[WorkRequestRead], response_model_by_alias=True)
async def list_pending_approvals(
    current_user: User = Depends(require_roles(Role.APPROVER, Role.ADMIN)),
    session: AsyncSession = Depends(get_db_session),
):
    return await ApprovalService(session).list_pending_requests()
