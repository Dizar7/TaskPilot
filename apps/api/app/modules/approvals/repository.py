from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.model import Approval


class ApprovalRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, approval: Approval) -> Approval:
        self.session.add(approval)
        await self.session.commit()
        await self.session.refresh(approval)
        return approval
