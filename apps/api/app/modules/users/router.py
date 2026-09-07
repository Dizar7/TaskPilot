from fastapi import APIRouter

from app.core.exceptions import NotImplementedApiError

router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
async def list_users():
    raise NotImplementedApiError("사용자 목록 조회는 관리자 권한으로 제한할 예정입니다.")


@router.get("/{user_id}")
async def get_user(user_id: str):
    raise NotImplementedApiError("사용자 상세 조회는 users 모듈에서 구현할 예정입니다.")


@router.patch("/{user_id}/role")
async def update_user_role(user_id: str):
    raise NotImplementedApiError("역할 변경은 관리자 권한으로 제한할 예정입니다.")
