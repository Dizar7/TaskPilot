import asyncio
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.session import async_session_maker
from app.main import app
from app.modules.approvals.model import Approval
from app.tests.test_requests import auth_headers, create_request, register_and_login


def count_approval_records(request_id: str) -> int:
    async def count() -> int:
        async with async_session_maker() as session:
            result = await session.execute(
                select(func.count()).select_from(Approval).where(
                    Approval.work_request_id == UUID(request_id),
                ),
            )
            return result.scalar_one()

    return asyncio.run(count())


def submit_request(client: TestClient, token: str) -> dict:
    request = create_request(client, token, "Approval target")
    response = client.post(
        f"/api/requests/{request['id']}/submit",
        headers=auth_headers(token),
    )
    assert response.status_code == 200
    assert response.json()["status"] == "PENDING"
    return response.json()


def test_approver_can_approve_pending_request_and_employee_cannot() -> None:
    with TestClient(app) as client:
        employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")
        admin_token = register_and_login(client, "ADMIN")
        pending_request = submit_request(client, employee_token)

        employee_approval = client.post(
            f"/api/requests/{pending_request['id']}/approve",
            headers=auth_headers(employee_token),
            json={},
        )
        assert employee_approval.status_code == 403

        pending_response = client.get("/api/approvals/pending", headers=auth_headers(approver_token))
        assert pending_response.status_code == 200
        assert pending_request["id"] in {item["id"] for item in pending_response.json()}

        approved_response = client.post(
            f"/api/requests/{pending_request['id']}/approve",
            headers=auth_headers(approver_token),
            json={"comment": "Approved"},
        )
        assert approved_response.status_code == 200
        assert approved_response.json()["status"] == "APPROVED"
        assert count_approval_records(pending_request["id"]) == 1

        approve_again = client.post(
            f"/api/requests/{pending_request['id']}/approve",
            headers=auth_headers(approver_token),
            json={},
        )
        assert approve_again.status_code == 409

        audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert audit_response.status_code == 200
        actions = {item["action"] for item in audit_response.json()}
        assert "REQUEST_CREATED" in actions
        assert "REQUEST_SUBMITTED" in actions
        assert "REQUEST_APPROVED" in actions


def test_reject_requires_comment_and_writes_audit_log() -> None:
    with TestClient(app) as client:
        employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")
        admin_token = register_and_login(client, "ADMIN")
        pending_request = submit_request(client, employee_token)

        missing_comment = client.post(
            f"/api/requests/{pending_request['id']}/reject",
            headers=auth_headers(approver_token),
            json={},
        )
        assert missing_comment.status_code == 422

        rejected_response = client.post(
            f"/api/requests/{pending_request['id']}/reject",
            headers=auth_headers(approver_token),
            json={"comment": "Budget rejected"},
        )
        assert rejected_response.status_code == 200
        assert rejected_response.json()["status"] == "REJECTED"
        assert count_approval_records(pending_request["id"]) == 1

        cancel_rejected = client.post(
            f"/api/requests/{pending_request['id']}/cancel",
            headers=auth_headers(employee_token),
        )
        assert cancel_rejected.status_code == 409

        audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert audit_response.status_code == 200
        rejected_logs = [
            item for item in audit_response.json() if item["action"] == "REQUEST_REJECTED"
        ]
        assert any(item["detail"] == "Budget rejected" for item in rejected_logs)


def test_audit_logs_are_admin_only() -> None:
    with TestClient(app) as client:
        employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")

        employee_response = client.get("/api/audit-logs", headers=auth_headers(employee_token))
        approver_response = client.get("/api/audit-logs", headers=auth_headers(approver_token))

        assert employee_response.status_code == 403
        assert approver_response.status_code == 403
