from json import JSONDecodeError
from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from app.common.enums import RequestStatus
from app.core.config import settings
from app.modules.ai.model import AiQuestionHistory
from app.modules.ai.parsers.request_draft_parser import parse_request_draft
from app.modules.ai.prompts.rag_prompt import RAG_ANSWER_PROMPT
from app.modules.ai.prompts.request_draft_prompt import REQUEST_DRAFT_PROMPT
from app.modules.ai.providers.gemini_provider import GeminiProvider, GeminiProviderError
from app.modules.ai.repository import AiQuestionHistoryRepository
from app.modules.ai.schema import AiAskResponse, RagReference
from app.modules.audit_logs.service import AuditLogService
from app.modules.requests.model import WorkRequest
from app.modules.requests.repository import WorkRequestRepository
from app.modules.users.model import User
from app.modules.vector_search.schema import SearchResult
from app.modules.vector_search.service import VectorSearchService

NO_CONTEXT_ANSWER = (
    "질문과 관련된 문서 근거를 찾지 못했습니다. 문서 내용과 관련된 질문으로 다시 검색해주세요. "
    "문서가 아직 검색 준비 전이라면 관리자에게 문서 분할과 검색 데이터 생성을 요청해주세요."
)

REFERENCE_PREVIEW_LENGTH = 120

# RAG 답변·요청서 초안 흐름
class AiService:
    def __init__(
        self,
        session: AsyncSession | None = None,
        provider: GeminiProvider | None = None,
    ) -> None:
        self.session = session
        self.provider = provider or GeminiProvider()
        self.vector_search_service = (
            VectorSearchService(session, self.provider) if session is not None else None
        )
        self.history_repository = AiQuestionHistoryRepository(session) if session is not None else None
        self.work_request_repository = WorkRequestRepository(session) if session is not None else None
        self.audit_log_service = AuditLogService(session) if session is not None else None

    async def generate_rag_answer(self, question: str, context: str) -> str:
        return await self.provider.generate_text(
            prompt=RAG_ANSWER_PROMPT.format(context=context, question=question),
        )

    async def ask(self, question: str, current_user: User) -> AiAskResponse:
        """질문 임베딩, 유사 문서 검색, 근거 기반 답변 생성을 순서대로 수행"""
        normalized_question = question.strip()
        if not normalized_question:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="질문은 필수입니다.",
            )

        if self.vector_search_service is None or self.history_repository is None or self.audit_log_service is None:
            raise RuntimeError("AiService requires a database session for RAG answers.")

        try:
            question_embedding = await self.vector_search_service.embed_question(normalized_question)
        except GeminiProviderError as exc:
            await self.audit_log_service.record(
                user_id=current_user.id,
                action="RAG_ANSWER_FAILED",
                target_type="ai_question",
                target_id=None,
                detail=exc.__class__.__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI 답변 생성에 실패했습니다. 잠시 후 다시 시도해주세요.",
            ) from exc

        # 질문과 가까운 문서 조각만 프롬프트 근거로 사용해 임의 답변 범위를 줄인다.
        search_results = await self.vector_search_service.search_similar_chunks(
            question_embedding,
            top_k=settings.rag_top_k,
            max_distance=settings.rag_max_distance,
        )

        references = [build_reference(result) for result in search_results]
        try:
            if search_results:
                answer = await self.generate_rag_answer(
                    normalized_question,
                    build_context(search_results),
                )
            else:
                answer = NO_CONTEXT_ANSWER
        except GeminiProviderError as exc:
            await self.audit_log_service.record(
                user_id=current_user.id,
                action="RAG_ANSWER_FAILED",
                target_type="ai_question",
                target_id=None,
                detail=exc.__class__.__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI 답변 생성에 실패했습니다. 잠시 후 다시 시도해주세요.",
            ) from exc

        await self.history_repository.create(
            AiQuestionHistory(
                user_id=current_user.id,
                question=normalized_question,
                answer=answer,
                references=[reference.model_dump(mode="json") for reference in references],
            )
        )
        await self.audit_log_service.record(
            user_id=current_user.id,
            action="RAG_ANSWER_GENERATED",
            target_type="ai_question",
            target_id=None,
            detail=normalized_question[:200],
        )
        return AiAskResponse(answer=answer, references=references)

    async def create_request_draft(self, message: str, current_user: User) -> WorkRequest:
        """자연어 요청을 구조화한 뒤 사용자가 검토할 DRAFT 상태로 저장"""
        normalized_message = message.strip()
        if not normalized_message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="요청 메시지는 필수입니다.",
            )

        if self.work_request_repository is None or self.audit_log_service is None:
            raise RuntimeError("AiService requires a database session for request drafts.")

        try:
            raw_response = await self.provider.generate_text(
                REQUEST_DRAFT_PROMPT.format(message=normalized_message),
            )
        except GeminiProviderError as exc:
            await self.audit_log_service.record(
                user_id=current_user.id,
                action="AI_REQUEST_DRAFT_FAILED",
                target_type="work_request",
                target_id=None,
                detail=exc.__class__.__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI 요청서 초안 생성에 실패했습니다. 잠시 후 다시 시도해주세요.",
            ) from exc

        # 모델 출력은 신뢰하지 않고 Pydantic 스키마를 통과한 값만 DB 모델로 변환
        try:
            draft = parse_request_draft(raw_response)
        except (JSONDecodeError, ValidationError, ValueError) as exc:
            await self.audit_log_service.record(
                user_id=current_user.id,
                action="AI_REQUEST_DRAFT_FAILED",
                target_type="work_request",
                target_id=None,
                detail=exc.__class__.__name__,
            )
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="AI 응답을 업무 요청 초안으로 변환할 수 없습니다.",
            ) from exc

        work_request = WorkRequest(
            requester_id=current_user.id,
            request_type=draft.request_type,
            title=draft.title,
            content=draft.content,
            amount=draft.amount,
            status=RequestStatus.DRAFT,
            ai_generated=True,
        )
        created_request = await self.work_request_repository.create(work_request)
        await self.audit_log_service.record(
            user_id=current_user.id,
            action="AI_REQUEST_DRAFT_CREATED",
            target_type="work_request",
            target_id=str(created_request.id),
            detail=created_request.title,
        )
        return created_request


def build_context(search_results: list[SearchResult]) -> str:
    """검색 결과에 문서 출처를 붙여 Gemini 프롬프트의 근거 문맥을 만듬"""
    return "\n\n".join(
        (
            f"[문서: {result.document_title} / chunkIndex: {result.chunk_index}]\n"
            f"{result.content}"
        )
        for result in search_results
    )


def build_reference(result: SearchResult) -> RagReference:
    """사용자 화면에 노출할 출처 미리보기를 제한된 길이로 생성"""
    content_preview = result.content.replace("\n", " ").strip()
    if len(content_preview) > REFERENCE_PREVIEW_LENGTH:
        content_preview = content_preview[:REFERENCE_PREVIEW_LENGTH].rstrip() + "..."
    return RagReference(
        document_id=result.document_id,
        document_title=result.document_title,
        chunk_id=result.chunk_id,
        chunk_index=result.chunk_index,
        content_preview=content_preview,
    )
