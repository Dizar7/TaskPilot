from uuid import UUID
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.dependencies import get_db_session
from app.modules.approvals.schema import ApprovalDecision
from app.modules.approvals.service import ApprovalService
from app.modules.auth.dependencies import get_current_user
from app.modules.requests.schema import WorkRequestCreate, WorkRequestRead, WorkRequestUpdate
from app.modules.requests.service import WorkRequestService
from app.modules.users.model import User

# 업무 요청 생성, 조회, 수정과 상태 변경 API
router = APIRouter(prefix="/requests", tags=["requests"])


@router.post(
    "",
    response_model=WorkRequestRead,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
)
async def create_request(
    payload: WorkRequestCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await WorkRequestService(session).create_request(payload, current_user)


@router.get("", response_model=list[WorkRequestRead], response_model_by_alias=True)
async def list_requests(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await WorkRequestService(session).list_requests(current_user)


@router.get("/{request_id}", response_model=WorkRequestRead, response_model_by_alias=True)
async def get_request(
    request_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await WorkRequestService(session).get_request(request_id, current_user)


@router.patch("/{request_id}", response_model=WorkRequestRead, response_model_by_alias=True)
async def update_request(
    request_id: UUID,
    payload: WorkRequestUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await WorkRequestService(session).update_request(request_id, payload, current_user)


@router.post("/{request_id}/submit", response_model=WorkRequestRead, response_model_by_alias=True)
async def submit_request(
    request_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await WorkRequestService(session).submit_request(request_id, current_user)


@router.post("/{request_id}/cancel", response_model=WorkRequestRead, response_model_by_alias=True)
async def cancel_request(
    request_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await WorkRequestService(session).cancel_request(request_id, current_user)


@router.post("/{request_id}/approve", response_model=WorkRequestRead, response_model_by_alias=True)
async def approve_request(
    request_id: UUID,
    payload: ApprovalDecision | None = None,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    decision = payload or ApprovalDecision()
    return await ApprovalService(session).approve_request(request_id, decision, current_user)


@router.post("/{request_id}/reject", response_model=WorkRequestRead, response_model_by_alias=True)
async def reject_request(
    request_id: UUID,
    payload: ApprovalDecision,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await ApprovalService(session).reject_request(request_id, payload, current_user)
