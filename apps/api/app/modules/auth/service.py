from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import Role
from app.core.security import create_access_token, verify_password
from app.modules.auth.schema import LoginRequest, RegisterRequest, TokenResponse
from app.modules.users.model import User
from app.modules.users.repository import UserRepository
from app.modules.users.schema import UserCreate
from app.modules.users.service import UserService


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.user_repository = UserRepository(session)
        self.user_service = UserService(session)

    async def register(self, payload: RegisterRequest) -> User:
        return await self.user_service.create_user(
            UserCreate(
                email=payload.email,
                password=payload.password,
                name=payload.name,
                date_of_birth=payload.date_of_birth,
                role=Role.EMPLOYEE,
            )
        )

    async def login(self, payload: LoginRequest) -> TokenResponse:
        user = await self.user_repository.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="이메일 또는 비밀번호가 올바르지 않습니다.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        access_token = create_access_token(
            subject=str(user.id),
            extra_claims={"role": user.role.value},
        )
        return TokenResponse(access_token=access_token)
