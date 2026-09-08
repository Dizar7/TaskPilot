from sqlalchemy.ext.asyncio import AsyncSession
from app.modules.approvals.model import Approval

# 승인 저장과 동시 처리 제어
class ApprovalRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, approval: Approval, *, commit: bool = True) -> Approval:
        self.session.add(approval)
        if commit:
            await self.session.commit()
            await self.session.refresh(approval)
        return approval
