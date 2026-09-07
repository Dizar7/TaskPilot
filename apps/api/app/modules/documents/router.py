from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import Role
from app.core.dependencies import get_db_session
from app.core.exceptions import NotImplementedApiError
from app.modules.auth.dependencies import get_current_user, require_roles
from app.modules.documents.schema import DocumentRead
from app.modules.documents.service import DocumentService
from app.modules.users.model import User
from app.modules.vector_search.schema import DocumentChunkRead
from app.modules.vector_search.service import DocumentChunkService, DocumentEmbeddingService

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post(
    "",
    response_model=DocumentRead,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    title: str = Form(..., min_length=1, max_length=200),
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles(Role.ADMIN)),
    session: AsyncSession = Depends(get_db_session),
):
    return await DocumentService(session).upload_document(
        title=title,
        file=file,
        current_user=current_user,
    )


@router.get("", response_model=list[DocumentRead], response_model_by_alias=True)
async def list_documents(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await DocumentService(session).list_documents()


@router.post(
    "/{document_id}/chunks",
    response_model=list[DocumentChunkRead],
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
)
async def create_document_chunks(
    document_id: UUID,
    current_user: User = Depends(require_roles(Role.ADMIN)),
    session: AsyncSession = Depends(get_db_session),
):
    return await DocumentChunkService(session).create_chunks(document_id, current_user)


@router.get(
    "/{document_id}/chunks",
    response_model=list[DocumentChunkRead],
    response_model_by_alias=True,
)
async def list_document_chunks(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await DocumentChunkService(session).list_chunks(document_id)


@router.post(
    "/{document_id}/embeddings",
    response_model=DocumentRead,
    response_model_by_alias=True,
)
async def generate_document_embeddings(
    document_id: UUID,
    current_user: User = Depends(require_roles(Role.ADMIN)),
    session: AsyncSession = Depends(get_db_session),
):
    return await DocumentEmbeddingService(session).generate_embeddings(document_id, current_user)


@router.get("/{document_id}", response_model=DocumentRead, response_model_by_alias=True)
async def get_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await DocumentService(session).get_document(document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID,
    current_user: User = Depends(require_roles(Role.ADMIN)),
    session: AsyncSession = Depends(get_db_session),
):
    await DocumentService(session).delete_document(document_id, current_user)


@router.post("/{document_id}/embed")
async def embed_document(document_id: UUID):
    raise NotImplementedApiError("embedding 작업은 /documents/{document_id}/embeddings API를 사용합니다.")
