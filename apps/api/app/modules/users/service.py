from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import hash_password
from app.modules.users.model import User
from app.modules.users.repository import UserRepository
from app.modules.users.schema import UserCreate

# 사용자 조회, 중복 확인과 비밀번호 암호화 저장 관리
class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = UserRepository(session)

    async def get_user(self, user_id: UUID) -> User | None:
        return await self.repository.get_by_id(user_id)

    async def get_user_by_email(self, email: str) -> User | None:
        return await self.repository.get_by_email(email)

    async def create_user(self, payload: UserCreate) -> User:
        existing_user = await self.repository.get_by_email(payload.email)
        if existing_user is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="이미 등록된 이메일입니다.",
            )

        try:
            return await self.repository.create(
                email=payload.email,
                password_hash=hash_password(payload.password),
                name=payload.name,
                date_of_birth=payload.date_of_birth,
                role=payload.role,
            )
        except IntegrityError as exc:
            await self.session.rollback()
            # 동시 가입 요청은 사전 조회를 함께 통과할 수 있어 DB 제약 조건도 다시 확인
            constraint = getattr(exc.orig.__cause__, "constraint_name", None)
            if constraint == "ix_users_email":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="이미 등록된 이메일입니다.",
                ) from exc
            raise
