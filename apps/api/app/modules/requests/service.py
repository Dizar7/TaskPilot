from collections.abc import Sequence
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.common.enums import RequestStatus, Role
from app.modules.audit_logs.service import AuditLogService
from app.modules.requests.model import WorkRequest
from app.modules.requests.repository import WorkRequestRepository
from app.modules.requests.schema import WorkRequestCreate, WorkRequestUpdate
from app.modules.users.model import User

# 업무 요청 생성, 수정과 상태 전환 규칙 관리
class WorkRequestService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = WorkRequestRepository(session)
        self.audit_log_service = AuditLogService(session)

    async def create_request(self, payload: WorkRequestCreate, current_user: User) -> WorkRequest:
        request = WorkRequest(
            requester_id=current_user.id,
            request_type=payload.request_type,
            title=payload.title,
            content=payload.content,
            amount=payload.amount,
            status=RequestStatus.DRAFT,
            ai_generated=False,
        )
        created_request = await self.repository.create(request)
        await self.audit_log_service.record(
            user_id=current_user.id,
            action="REQUEST_CREATED",
            target_type="work_request",
            target_id=str(created_request.id),
            detail=created_request.title,
        )
        return created_request

    async def list_requests(self, current_user: User) -> Sequence[WorkRequest]:
        # 승인 담당자는 전체 요청을 보고, 일반 사용자는 본인이 만든 요청만 조회
        if current_user.role in {Role.APPROVER, Role.ADMIN}:
            return await self.repository.list_all()
        return await self.repository.list_by_requester(current_user.id)

    async def get_request(self, request_id: UUID, current_user: User) -> WorkRequest:
        request = await self._get_existing_request(request_id)
        self._ensure_view_allowed(request, current_user)
        return request

    async def update_request(
        self,
        request_id: UUID,
        payload: WorkRequestUpdate,
        current_user: User,
    ) -> WorkRequest:
        request = await self._get_existing_request(request_id, for_update=True)
        self._ensure_owner(request, current_user)
        if request.status != RequestStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="DRAFT 상태의 요청만 수정할 수 있습니다.",
            )

        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(request, field, value)

        updated_request = await self.repository.save(request)
        await self.audit_log_service.record(
            user_id=current_user.id,
            action="REQUEST_UPDATED",
            target_type="work_request",
            target_id=str(updated_request.id),
            detail=", ".join(sorted(update_data.keys())) if update_data else None,
        )
        return updated_request

    async def submit_request(self, request_id: UUID, current_user: User) -> WorkRequest:
        request = await self._get_existing_request(request_id, for_update=True)
        self._ensure_owner(request, current_user)
        if request.status != RequestStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="DRAFT 상태의 요청만 제출할 수 있습니다.",
            )

        # 초안 제출은 DRAFT에서 PENDING으로만 이동 가능
        request.status = RequestStatus.PENDING
        submitted_request = await self.repository.save(request)
        await self.audit_log_service.record(
            user_id=current_user.id,
            action="REQUEST_SUBMITTED",
            target_type="work_request",
            target_id=str(submitted_request.id),
            detail=None,
        )
        return submitted_request

    async def cancel_request(self, request_id: UUID, current_user: User) -> WorkRequest:
        request = await self._get_existing_request(request_id, for_update=True)
        self._ensure_owner(request, current_user)
        if request.status not in {RequestStatus.DRAFT, RequestStatus.PENDING}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="DRAFT 또는 PENDING 상태의 요청만 취소할 수 있습니다.",
            )

        # 승인 결과가 확정된 요청은 취소할 수 없도록 상태 범위 제한
        request.status = RequestStatus.CANCELLED
        cancelled_request = await self.repository.save(request)
        await self.audit_log_service.record(
            user_id=current_user.id,
            action="REQUEST_CANCELLED",
            target_type="work_request",
            target_id=str(cancelled_request.id),
            detail=None,
        )
        return cancelled_request

    async def _get_existing_request(
        self,
        request_id: UUID,
        *,
        for_update: bool = False,
    ) -> WorkRequest:
        # 상태를 바꾸는 요청은 같은 행을 잠가 동시에 들어온 다른 변경과 순서를 보장
        if for_update:
            request = await self.repository.get_by_id_for_update(request_id)
        else:
            request = await self.repository.get_by_id(request_id)
        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="업무 요청을 찾을 수 없습니다.",
            )
        return request

    def _ensure_view_allowed(self, request: WorkRequest, current_user: User) -> None:
        if current_user.role in {Role.APPROVER, Role.ADMIN}:
            return
        self._ensure_owner(request, current_user)

    def _ensure_owner(self, request: WorkRequest, current_user: User) -> None:
        if request.requester_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="해당 업무 요청에 접근할 권한이 없습니다.",
            )
