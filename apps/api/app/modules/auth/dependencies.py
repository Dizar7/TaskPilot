from collections.abc import Callable
from uuid import UUID
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.common.enums import Role
from app.core.dependencies import get_db_session
from app.core.security import decode_access_token
from app.modules.users.model import User
from app.modules.users.repository import UserRepository

# 로그인 사용자 확인과 역할별 접근 권한 검사
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    """JWT의 사용자 ID를 검증한 뒤 현재 DB에 존재하는 사용자만 인증"""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="인증 정보가 유효하지 않습니다.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_access_token(token)
    if payload is None or payload.get("sub") is None:
        raise credentials_error

    try:
        user_id = UUID(str(payload["sub"]))
    except ValueError as exc:
        raise credentials_error from exc

    user = await UserRepository(session).get_by_id(user_id)
    if user is None:
        raise credentials_error

    return user


def require_roles(*allowed_roles: Role) -> Callable[[User], User]:
    """라우터에서 재사용할 수 있는 역할 기반 접근 제어 의존성을 만듬"""
    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="접근 권한이 없습니다.",
            )
        return current_user

    return dependency
