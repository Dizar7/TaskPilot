import asyncio
from datetime import date, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.common.enums import Role
from app.db.session import async_session_maker
from app.main import app
from app.modules.users.model import User
from app.modules.users.repository import UserRepository
from app.modules.users.schema import UserCreate
from app.modules.users.service import UserService


def registration_payload(**overrides) -> dict:
    payload = {
        "email": f"auth-{uuid4()}@example.com",
        "password": "password123",
        "name": "Auth User",
    }
    payload.update(overrides)
    return payload


def test_register_creates_employee_without_birth_date() -> None:
    with TestClient(app) as client:
        response = client.post("/api/auth/register", json=registration_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "EMPLOYEE"
    assert body["dateOfBirth"] is None


def test_register_stores_optional_birth_date() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register",
            json=registration_payload(dateOfBirth="1990-01-15"),
        )

    assert response.status_code == 201
    assert response.json()["dateOfBirth"] == "1990-01-15"


def test_register_rejects_future_birth_date() -> None:
    future_date = (date.today() + timedelta(days=1)).isoformat()

    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register",
            json=registration_payload(dateOfBirth=future_date),
        )

    assert response.status_code == 422


def test_register_rejects_role_field() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register",
            json=registration_payload(role="ADMIN"),
        )

    assert response.status_code == 422


def test_user_service_can_create_admin() -> None:
    async def create_admin():
        async with async_session_maker() as session:
            return await UserService(session).create_user(
                UserCreate(
                    email=f"admin-{uuid4()}@example.com",
                    password="password123",
                    name="Admin User",
                    role=Role.ADMIN,
                )
            )

    user = asyncio.run(create_admin())

    assert user.role == Role.ADMIN


def test_user_service_rejects_duplicate_email() -> None:
    email = f"duplicate-{uuid4()}@example.com"
    payload = UserCreate(
        email=email,
        password="password123",
        name="Duplicate User",
        role=Role.ADMIN,
    )

    async def create_twice() -> None:
        async with async_session_maker() as session:
            service = UserService(session)
            await service.create_user(payload)
            await service.create_user(payload)

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(create_twice())

    assert exc_info.value.status_code == 409


def test_create_admin_function_creates_admin() -> None:
    from app.scripts.create_admin import create_admin

    user = asyncio.run(
        create_admin(
            name="CLI Admin",
            email=f"cli-admin-{uuid4()}@example.com",
            password="password123",
        )
    )

    assert user.role == Role.ADMIN


async def test_concurrent_registration_returns_conflict(monkeypatch) -> None:
    payload = registration_payload()
    original_lookup = UserRepository.get_by_email
    both_checked = asyncio.Event()
    checked = 0

    async def synchronized_lookup(self, email):
        nonlocal checked
        user = await original_lookup(self, email)
        if email == payload["email"] and user is None:
            checked += 1
            if checked == 2:
                both_checked.set()
            await asyncio.wait_for(both_checked.wait(), timeout=5)
        return user

    # Force both requests past the pre-check; inserts still use the real database.
    monkeypatch.setattr(UserRepository, "get_by_email", synchronized_lookup)
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    ) as client:
        responses = await asyncio.gather(
            client.post("/api/auth/register", json=payload),
            client.post("/api/auth/register", json=payload),
        )

    assert sorted(response.status_code for response in responses) == [201, 409]
    conflict = next(response for response in responses if response.status_code == 409)
    assert conflict.json()["detail"] == "이미 등록된 이메일입니다."
    async with async_session_maker() as session:
        count = await session.scalar(
            select(func.count()).select_from(User).where(User.email == payload["email"])
        )
        assert count == 1


async def test_user_creation_preserves_other_integrity_errors() -> None:
    # Bypass input validation to exercise a non-email database constraint.
    payload = UserCreate.model_construct(
        email=f"invalid-{uuid4()}@example.com",
        password="password123",
        name=None,
        date_of_birth=None,
        role=Role.EMPLOYEE,
    )
    async with async_session_maker() as session:
        with pytest.raises(IntegrityError):
            await UserService(session).create_user(payload)
        assert await session.scalar(select(func.count()).select_from(User)) == 0
