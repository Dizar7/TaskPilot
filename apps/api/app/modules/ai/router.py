from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.dependencies import get_db_session
from app.modules.ai.schema import AiAskRequest, AiAskResponse, RequestDraftRequest
from app.modules.ai.service import AiService
from app.modules.auth.dependencies import get_current_user
from app.modules.requests.schema import WorkRequestRead
from app.modules.users.model import User

# 문서 기반 답변과 AI 업무 요청서 초안 생성 API
router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/ask", response_model=AiAskResponse, response_model_by_alias=True)
async def ask_question(
    payload: AiAskRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await AiService(session).ask(payload.question, current_user)


@router.post(
    "/request-draft",
    response_model=WorkRequestRead,
    response_model_by_alias=True,
    status_code=201,
)
async def create_request_draft(
    payload: RequestDraftRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    return await AiService(session).create_request_draft(payload.message, current_user)
