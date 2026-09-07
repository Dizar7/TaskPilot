from collections.abc import Sequence
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.common.enums import RequestStatus, Role
from app.modules.approvals.model import Approval
from app.modules.approvals.repository import ApprovalRepository
from app.modules.approvals.schema import ApprovalDecision
from app.modules.audit_logs.service import AuditLogService
from app.modules.requests.model import WorkRequest
from app.modules.requests.repository import WorkRequestRepository
from app.modules.users.model import User


# 업무 요청 승인·반려와 승인 이력 저장 관리
class ApprovalService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.request_repository = WorkRequestRepository(session)
        self.approval_repository = ApprovalRepository(session)
        self.audit_log_service = AuditLogService(session)

    async def list_pending_requests(self) -> Sequence[WorkRequest]:
        return await self.request_repository.list_by_status(RequestStatus.PENDING)

    async def approve_request(
        self,
        request_id: UUID,
        payload: ApprovalDecision,
        current_user: User,
    ) -> WorkRequest:
        self._ensure_approval_role(current_user)
        request = await self._get_pending_request(request_id)

        return await self._save_decision(
            request=request,
            decision=RequestStatus.APPROVED,
            comment=payload.comment,
            current_user=current_user,
        )

    async def reject_request(
        self,
        request_id: UUID,
        payload: ApprovalDecision,
        current_user: User,
    ) -> WorkRequest:
        self._ensure_approval_role(current_user)
        if payload.comment is None or not payload.comment.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="반려 사유는 필수입니다.",
            )

        request = await self._get_pending_request(request_id)
        return await self._save_decision(
            request=request,
            decision=RequestStatus.REJECTED,
            comment=payload.comment.strip(),
            current_user=current_user,
        )

    async def _save_decision(
        self,
        *,
        request: WorkRequest,
        decision: RequestStatus,
        comment: str | None,
        current_user: User,
    ) -> WorkRequest:
        # 요청 상태, 승인 이력, 감사 로그 중 하나라도 실패하면 전체 변경을 되돌림
        try:
            request.status = decision
            await self.request_repository.save(request, commit=False)
            await self.approval_repository.create(
                Approval(
                    work_request_id=request.id,
                    approver_id=current_user.id,
                    status=decision,
                    comment=comment,
                ),
                commit=False,
            )
            action = (
                "REQUEST_APPROVED"
                if decision == RequestStatus.APPROVED
                else "REQUEST_REJECTED"
            )
            await self.audit_log_service.record(
                user_id=current_user.id,
                action=action,
                target_type="work_request",
                target_id=str(request.id),
                detail=comment,
                commit=False,
            )
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        await self.session.refresh(request)
        return request

    async def _get_pending_request(self, request_id: UUID) -> WorkRequest:
        """승인과 반려가 같은 상태 검증 규칙을 사용하도록 공통 처리"""
        # 행 잠금은 같은 요청에 대한 동시 승인·반려가 모두 저장되는 것을 막는다.
        request = await self.request_repository.get_by_id_for_update(request_id)
        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="업무 요청을 찾을 수 없습니다.",
            )
        if request.status != RequestStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="PENDING 상태의 요청만 승인 또는 반려할 수 있습니다.",
            )
        return request

    def _ensure_approval_role(self, current_user: User) -> None:
        if current_user.role not in {Role.APPROVER, Role.ADMIN}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="승인 또는 반려 권한이 없습니다.",
            )
