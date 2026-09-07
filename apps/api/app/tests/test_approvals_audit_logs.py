import asyncio
from uuid import UUID
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from app.db.session import async_session_maker
from app.main import app
from app.modules.approvals.model import Approval
from app.modules.approvals.repository import ApprovalRepository
from app.modules.approvals.schema import ApprovalDecision
from app.modules.approvals.service import ApprovalService
from app.modules.requests.service import WorkRequestService
from app.modules.users.repository import UserRepository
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


def test_approval_rolls_back_when_approval_history_write_fails(monkeypatch) -> None:
    with TestClient(app, raise_server_exceptions=False) as client:
        employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")
        pending_request = submit_request(client, employee_token)

        async def fail_create(self, approval, **kwargs):
            raise RuntimeError("approval history unavailable")

        monkeypatch.setattr(ApprovalRepository, "create", fail_create)
        response = client.post(
            f"/api/requests/{pending_request['id']}/approve",
            headers=auth_headers(approver_token),
            json={"comment": "Approved"},
        )

        assert response.status_code == 500
        detail_response = client.get(
            f"/api/requests/{pending_request['id']}",
            headers=auth_headers(employee_token),
        )
        assert detail_response.json()["status"] == "PENDING"
        assert count_approval_records(pending_request["id"]) == 0


def test_concurrent_approval_decisions_create_only_one_result() -> None:
    with TestClient(app) as client:
        employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")
        admin_token = register_and_login(client, "ADMIN")
        pending_request = submit_request(client, employee_token)
        approver_id = UUID(client.get("/api/auth/me", headers=auth_headers(approver_token)).json()["id"])
        admin_id = UUID(client.get("/api/auth/me", headers=auth_headers(admin_token)).json()["id"])

    async def decide_concurrently():
        class SlowApprovalService(ApprovalService):
            async def _get_pending_request(self, request_id: UUID):
                request = await super()._get_pending_request(request_id)
                await asyncio.sleep(0.1)
                return request

        async with async_session_maker() as approver_session, async_session_maker() as admin_session:
            approver = await UserRepository(approver_session).get_by_id(approver_id)
            admin = await UserRepository(admin_session).get_by_id(admin_id)
            return await asyncio.gather(
                SlowApprovalService(approver_session).approve_request(
                    UUID(pending_request["id"]),
                    ApprovalDecision(comment="Approved"),
                    approver,
                ),
                SlowApprovalService(admin_session).reject_request(
                    UUID(pending_request["id"]),
                    ApprovalDecision(comment="Rejected"),
                    admin,
                ),
                return_exceptions=True,
            )

    results = asyncio.run(decide_concurrently())
    conflicts = [result for result in results if isinstance(result, HTTPException)]
    assert len(conflicts) == 1
    assert conflicts[0].status_code == 409
    assert count_approval_records(pending_request["id"]) == 1


def test_approval_and_cancellation_cannot_overwrite_each_other() -> None:
    with TestClient(app) as client:
        employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")
        pending_request = submit_request(client, employee_token)
        employee_id = UUID(client.get("/api/auth/me", headers=auth_headers(employee_token)).json()["id"])
        approver_id = UUID(client.get("/api/auth/me", headers=auth_headers(approver_token)).json()["id"])

    async def decide_and_cancel_concurrently():
        approval_locked = asyncio.Event()

        class SlowApprovalService(ApprovalService):
            async def _get_pending_request(self, request_id: UUID):
                request = await super()._get_pending_request(request_id)
                approval_locked.set()
                await asyncio.sleep(0.1)
                return request

        async with async_session_maker() as approver_session, async_session_maker() as employee_session:
            approver = await UserRepository(approver_session).get_by_id(approver_id)
            employee = await UserRepository(employee_session).get_by_id(employee_id)

            async def cancel_after_approval_lock():
                await approval_locked.wait()
                return await WorkRequestService(employee_session).cancel_request(
                    UUID(pending_request["id"]),
                    employee,
                )

            return await asyncio.gather(
                SlowApprovalService(approver_session).approve_request(
                    UUID(pending_request["id"]),
                    ApprovalDecision(comment="Approved"),
                    approver,
                ),
                cancel_after_approval_lock(),
                return_exceptions=True,
            )

    results = asyncio.run(decide_and_cancel_concurrently())
    conflicts = [result for result in results if isinstance(result, HTTPException)]
    assert len(conflicts) == 1
    assert conflicts[0].status_code == 409
    assert count_approval_records(pending_request["id"]) == 1


def test_audit_logs_are_admin_only() -> None:
    with TestClient(app) as client:
        employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")

        employee_response = client.get("/api/audit-logs", headers=auth_headers(employee_token))
        approver_response = client.get("/api/audit-logs", headers=auth_headers(approver_token))

        assert employee_response.status_code == 403
        assert approver_response.status_code == 403
