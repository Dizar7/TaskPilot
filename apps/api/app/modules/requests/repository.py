from collections.abc import Sequence
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.common.enums import RequestStatus
from app.modules.requests.model import WorkRequest

# 업무 요청 DB 조회·저장
class WorkRequestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, request: WorkRequest) -> WorkRequest:
        self.session.add(request)
        await self.session.commit()
        await self.session.refresh(request)
        return request

    async def get_by_id(self, request_id: UUID) -> WorkRequest | None:
        return await self.session.get(WorkRequest, request_id)

    async def get_by_id_for_update(self, request_id: UUID) -> WorkRequest | None:
        result = await self.session.execute(
            select(WorkRequest)
            .where(WorkRequest.id == request_id)
            .with_for_update(),
        )
        return result.scalar_one_or_none()

    async def list_all(self) -> Sequence[WorkRequest]:
        result = await self.session.execute(
            select(WorkRequest).order_by(WorkRequest.created_at.desc()),
        )
        return result.scalars().all()

    async def list_by_requester(self, requester_id: UUID) -> Sequence[WorkRequest]:
        result = await self.session.execute(
            select(WorkRequest)
            .where(WorkRequest.requester_id == requester_id)
            .order_by(WorkRequest.created_at.desc()),
        )
        return result.scalars().all()

    async def list_by_status(self, status: RequestStatus) -> Sequence[WorkRequest]:
        result = await self.session.execute(
            select(WorkRequest)
            .where(WorkRequest.status == status)
            .order_by(WorkRequest.created_at.desc()),
        )
        return result.scalars().all()

    async def save(self, request: WorkRequest, *, commit: bool = True) -> WorkRequest:
        self.session.add(request)
        if commit:
            await self.session.commit()
            await self.session.refresh(request)
        return request
