import asyncio
from datetime import datetime

from fastapi.testclient import TestClient

from app.common.enums import Role
from app.db.session import async_session_maker
from app.main import app
from app.modules.users.schema import UserCreate
from app.modules.users.service import UserService


def register_and_login(client: TestClient, role: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    email = f"requests-{role.lower()}-{timestamp}@example.com"
    password = "password123"

    async def create_test_user() -> None:
        async with async_session_maker() as session:
            await UserService(session).create_user(
                UserCreate(
                    email=email,
                    password=password,
                    name=f"{role} User",
                    role=Role(role),
                )
            )

    asyncio.run(create_test_user())
    login_response = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    return login_response.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_request(client: TestClient, token: str, title: str = "Laptop purchase") -> dict:
    response = client.post(
        "/api/requests",
        headers=auth_headers(token),
        json={
            "requestType": "PURCHASE",
            "title": title,
            "content": "Need a laptop for onboarding.",
            "amount": "1200.00",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_employee_can_create_update_submit_and_cancel_own_request() -> None:
    with TestClient(app) as client:
        token = register_and_login(client, "EMPLOYEE")
        admin_token = register_and_login(client, "ADMIN")

        created = create_request(client, token)

        assert created["requestType"] == "PURCHASE"
        assert created["status"] == "DRAFT"
        assert created["aiGenerated"] is False
        assert "requesterId" in created
        assert "requester_id" not in created

        request_id = created["id"]
        update_response = client.patch(
            f"/api/requests/{request_id}",
            headers=auth_headers(token),
            json={"title": "Updated title"},
        )
        assert update_response.status_code == 200
        assert update_response.json()["title"] == "Updated title"

        submit_response = client.post(
            f"/api/requests/{request_id}/submit",
            headers=auth_headers(token),
        )
        assert submit_response.status_code == 200
        assert submit_response.json()["status"] == "PENDING"

        blocked_update = client.patch(
            f"/api/requests/{request_id}",
            headers=auth_headers(token),
            json={"title": "Blocked"},
        )
        assert blocked_update.status_code == 409

        cancel_response = client.post(
            f"/api/requests/{request_id}/cancel",
            headers=auth_headers(token),
        )
        assert cancel_response.status_code == 200
        assert cancel_response.json()["status"] == "CANCELLED"

        audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert audit_response.status_code == 200
        actions = {item["action"] for item in audit_response.json()}
        assert "REQUEST_CREATED" in actions
        assert "REQUEST_UPDATED" in actions
        assert "REQUEST_SUBMITTED" in actions
        assert "REQUEST_CANCELLED" in actions


def test_employee_only_sees_own_requests_and_approver_sees_all() -> None:
    with TestClient(app) as client:
        employee_token = register_and_login(client, "EMPLOYEE")
        other_employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")

        own_request = create_request(client, employee_token, "Own request")
        other_request = create_request(client, other_employee_token, "Other request")

        employee_list = client.get("/api/requests", headers=auth_headers(employee_token))
        assert employee_list.status_code == 200
        employee_ids = {item["id"] for item in employee_list.json()}
        assert own_request["id"] in employee_ids
        assert other_request["id"] not in employee_ids

        forbidden_detail = client.get(
            f"/api/requests/{other_request['id']}",
            headers=auth_headers(employee_token),
        )
        assert forbidden_detail.status_code == 403

        approver_list = client.get("/api/requests", headers=auth_headers(approver_token))
        assert approver_list.status_code == 200
        approver_ids = {item["id"] for item in approver_list.json()}
        assert own_request["id"] in approver_ids
        assert other_request["id"] in approver_ids
