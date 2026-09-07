import asyncio
from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from app.common.enums import Role
from app.db.session import async_session_maker
from app.modules.users.model import User
from app.modules.users.schema import UserCreate
from app.modules.users.service import UserService


async def create_admin(*, name: str, email: str, password: str) -> User:
    payload = UserCreate(
        name=name,
        email=email,
        password=password,
        role=Role.ADMIN,
    )
    async with async_session_maker() as session:
        return await UserService(session).create_user(payload)


def main() -> None:
    name = input("이름: ").strip()
    email = input("이메일: ").strip()
    password = getpass("비밀번호: ")

    try:
        user = asyncio.run(create_admin(name=name, email=email, password=password))
    except ValidationError as exc:
        first_error = exc.errors()[0]["msg"]
        raise SystemExit(f"입력값이 올바르지 않습니다: {first_error}") from exc
    except HTTPException as exc:
        raise SystemExit(str(exc.detail)) from exc

    print(f"ADMIN 계정이 생성되었습니다: {user.email}")


if __name__ == "__main__":
    main()
