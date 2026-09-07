from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import EmbeddingStatus
from app.modules.documents.model import Document


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, document: Document) -> Document:
        self.session.add(document)
        await self.session.commit()
        await self.session.refresh(document)
        return document

    async def get_by_id(self, document_id: UUID) -> Document | None:
        return await self.session.get(Document, document_id)

    async def list_all(self) -> Sequence[Document]:
        result = await self.session.execute(
            select(Document).order_by(Document.created_at.desc()),
        )
        return result.scalars().all()

    async def delete(self, document: Document) -> None:
        await self.session.delete(document)
        await self.session.commit()

    async def update_embedding_status(
        self,
        document: Document,
        embedding_status: EmbeddingStatus,
        *,
        commit: bool = True,
    ) -> Document:
        document.embedding_status = embedding_status
        self.session.add(document)
        if commit:
            await self.session.commit()
            await self.session.refresh(document)
        return document
