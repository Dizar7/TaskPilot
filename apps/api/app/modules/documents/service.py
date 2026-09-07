from collections.abc import Sequence
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import EmbeddingStatus
from app.modules.audit_logs.service import AuditLogService
from app.modules.documents.model import Document
from app.modules.documents.repository import DocumentRepository
from app.modules.users.model import User

SUPPORTED_TEXT_EXTENSIONS = {".txt", ".md"}
MAX_DOCUMENT_BYTES = 2 * 1024 * 1024


class DocumentService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = DocumentRepository(session)
        self.audit_log_service = AuditLogService(session)

    async def upload_document(self, *, title: str, file: UploadFile, current_user: User) -> Document:
        normalized_title = title.strip()
        if not normalized_title:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="문서 제목은 필수입니다.",
            )

        file_name = self._validate_file_name(file.filename)
        content = await self._read_text_content(file)

        document = Document(
            title=normalized_title,
            file_name=file_name,
            content=content,
            uploaded_by=current_user.id,
            embedding_status=EmbeddingStatus.PENDING,
        )
        created_document = await self.repository.create(document)
        await self.audit_log_service.record(
            user_id=current_user.id,
            action="DOCUMENT_UPLOADED",
            target_type="document",
            target_id=str(created_document.id),
            detail=created_document.file_name,
        )
        return created_document

    async def list_documents(self) -> Sequence[Document]:
        return await self.repository.list_all()

    async def get_document(self, document_id: UUID) -> Document:
        return await self._get_existing_document(document_id)

    async def delete_document(self, document_id: UUID, current_user: User) -> None:
        document = await self._get_existing_document(document_id)
        file_name = document.file_name
        await self.repository.delete(document)
        await self.audit_log_service.record(
            user_id=current_user.id,
            action="DOCUMENT_DELETED",
            target_type="document",
            target_id=str(document_id),
            detail=file_name,
        )

    async def _get_existing_document(self, document_id: UUID) -> Document:
        document = await self.repository.get_by_id(document_id)
        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="문서를 찾을 수 없습니다.",
            )
        return document

    def _validate_file_name(self, file_name: str | None) -> str:
        if file_name is None or not file_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="파일 이름이 필요합니다.",
            )

        normalized_file_name = Path(file_name).name
        extension = Path(normalized_file_name).suffix.lower()
        if extension not in SUPPORTED_TEXT_EXTENSIONS:
            # TODO: PDF parsing/upload support will be added in a later document phase.
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="txt, md 파일만 업로드할 수 있습니다.",
            )
        return normalized_file_name

    async def _read_text_content(self, file: UploadFile) -> str:
        raw_content = await file.read(MAX_DOCUMENT_BYTES + 1)
        if len(raw_content) > MAX_DOCUMENT_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="문서 파일은 2MB 이하만 업로드할 수 있습니다.",
            )

        try:
            content = raw_content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="문서는 UTF-8 텍스트 파일이어야 합니다.",
            ) from exc

        if not content.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="빈 파일 또는 내용이 없는 문서는 업로드할 수 없습니다.",
            )
        return content
