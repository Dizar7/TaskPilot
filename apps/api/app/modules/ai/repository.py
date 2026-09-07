from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.model import AiQuestionHistory


class AiQuestionHistoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, history: AiQuestionHistory) -> AiQuestionHistory:
        self.session.add(history)
        await self.session.commit()
        await self.session.refresh(history)
        return history
