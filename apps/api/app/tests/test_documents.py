import asyncio
from fastapi.testclient import TestClient
from sqlalchemy import update
from app.db.session import async_session_maker
from app.main import app
from app.modules.ai.providers.gemini_provider import GeminiProvider
from app.modules.documents.model import Document
from app.tests.test_requests import auth_headers, register_and_login


def upload_document(
    client: TestClient,
    token: str,
    *,
    title: str = "Policy",
    file_name: str = "policy.md",
    content: bytes = b"# Policy\nUse approved devices.",
):
    return client.post(
        "/api/documents",
        headers=auth_headers(token),
        data={"title": title},
        files={"file": (file_name, content, "text/markdown")},
    )


async def set_document_content(document_id: str, content: str) -> None:
    async with async_session_maker() as session:
        await session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(content=content),
        )
        await session.commit()


def test_admin_can_upload_list_get_and_delete_document() -> None:
    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")
        employee_token = register_and_login(client, "EMPLOYEE")

        upload_response = upload_document(client, admin_token)
        assert upload_response.status_code == 201
        uploaded = upload_response.json()
        assert uploaded["title"] == "Policy"
        assert uploaded["fileName"] == "policy.md"
        assert uploaded["content"] == "# Policy\nUse approved devices."
        assert uploaded["embeddingStatus"] == "PENDING"
        assert "uploadedBy" in uploaded

        list_response = client.get("/api/documents", headers=auth_headers(employee_token))
        assert list_response.status_code == 200
        assert uploaded["id"] in {item["id"] for item in list_response.json()}

        detail_response = client.get(
            f"/api/documents/{uploaded['id']}",
            headers=auth_headers(employee_token),
        )
        assert detail_response.status_code == 200
        assert detail_response.json()["content"] == "# Policy\nUse approved devices."

        delete_response = client.delete(
            f"/api/documents/{uploaded['id']}",
            headers=auth_headers(admin_token),
        )
        assert delete_response.status_code == 204
        assert not delete_response.content

        missing_response = client.get(
            f"/api/documents/{uploaded['id']}",
            headers=auth_headers(employee_token),
        )
        assert missing_response.status_code == 404

        audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert audit_response.status_code == 200
        actions = {item["action"] for item in audit_response.json()}
        assert "DOCUMENT_UPLOADED" in actions
        assert "DOCUMENT_DELETED" in actions


def test_document_upload_and_delete_are_admin_only() -> None:
    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")
        employee_token = register_and_login(client, "EMPLOYEE")

        employee_upload = upload_document(client, employee_token)
        assert employee_upload.status_code == 403

        uploaded = upload_document(client, admin_token).json()
        employee_delete = client.delete(
            f"/api/documents/{uploaded['id']}",
            headers=auth_headers(employee_token),
        )
        assert employee_delete.status_code == 403


def test_document_upload_rejects_unsupported_empty_and_large_files() -> None:
    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")

        unsupported = upload_document(
            client,
            admin_token,
            file_name="policy.pdf",
            content=b"%PDF-1.4",
        )
        assert unsupported.status_code == 400

        empty = upload_document(
            client,
            admin_token,
            file_name="empty.txt",
            content=b"  \n\t",
        )
        assert empty.status_code == 400

        large = upload_document(
            client,
            admin_token,
            file_name="large.txt",
            content=b"a" * (2 * 1024 * 1024 + 1),
        )
        assert large.status_code == 400


def test_admin_can_create_and_regenerate_document_chunks() -> None:
    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")
        employee_token = register_and_login(client, "EMPLOYEE")
        content = "\n\n".join(f"{index} " + ("가나다라마바사" * 70) for index in range(5))
        uploaded = upload_document(
            client,
            admin_token,
            title="Chunk target",
            file_name="chunk-target.md",
            content=content.encode(),
        ).json()

        create_response = client.post(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(admin_token),
        )
        assert create_response.status_code == 201
        chunks = create_response.json()
        assert len(chunks) > 1
        assert [chunk["chunkIndex"] for chunk in chunks] == list(range(len(chunks)))
        assert all(chunk["documentId"] == uploaded["id"] for chunk in chunks)
        assert all(chunk["content"].strip() for chunk in chunks)
        assert all(chunk["embeddingVector"] is None for chunk in chunks)

        first_chunk_ids = {chunk["id"] for chunk in chunks}
        regenerate_response = client.post(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(admin_token),
        )
        assert regenerate_response.status_code == 201
        regenerated_chunks = regenerate_response.json()
        assert len(regenerated_chunks) == len(chunks)
        assert {chunk["id"] for chunk in regenerated_chunks}.isdisjoint(first_chunk_ids)

        list_response = client.get(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(employee_token),
        )
        assert list_response.status_code == 200
        assert [chunk["chunkIndex"] for chunk in list_response.json()] == list(range(len(chunks)))

        detail_response = client.get(
            f"/api/documents/{uploaded['id']}",
            headers=auth_headers(employee_token),
        )
        assert detail_response.status_code == 200
        assert detail_response.json()["embeddingStatus"] == "PENDING"

        audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert audit_response.status_code == 200
        actions = {item["action"] for item in audit_response.json()}
        assert "DOCUMENT_CHUNKED" in actions


def test_document_chunk_creation_is_admin_only() -> None:
    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")
        employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")
        uploaded = upload_document(client, admin_token).json()

        employee_response = client.post(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(employee_token),
        )
        assert employee_response.status_code == 403

        approver_response = client.post(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(approver_token),
        )
        assert approver_response.status_code == 403


def test_document_chunks_require_existing_and_non_empty_document() -> None:
    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")
        employee_token = register_and_login(client, "EMPLOYEE")
        missing_document_id = "00000000-0000-0000-0000-000000000000"

        missing_create = client.post(
            f"/api/documents/{missing_document_id}/chunks",
            headers=auth_headers(admin_token),
        )
        assert missing_create.status_code == 404

        missing_list = client.get(
            f"/api/documents/{missing_document_id}/chunks",
            headers=auth_headers(employee_token),
        )
        assert missing_list.status_code == 404

        uploaded = upload_document(client, admin_token).json()
        asyncio.run(set_document_content(uploaded["id"], " \n\t "))

        empty_create = client.post(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(admin_token),
        )
        assert empty_create.status_code == 400


def test_admin_can_generate_document_chunk_embeddings(monkeypatch) -> None:
    batch_calls: list[list[str]] = []

    async def fake_generate_embeddings(
        self: GeminiProvider,
        texts: list[str],
    ) -> list[list[float]]:
        batch_calls.append(texts)
        return [[1.0, 0.5, 0.25] for _ in texts]

    monkeypatch.setattr(GeminiProvider, "generate_embeddings", fake_generate_embeddings, raising=False)

    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")
        employee_token = register_and_login(client, "EMPLOYEE")
        uploaded = upload_document(
            client,
            admin_token,
            content=("검색 대상 문서입니다.\n\n" * 120).encode(),
        ).json()
        chunk_response = client.post(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(admin_token),
        )
        assert chunk_response.status_code == 201

        embedding_response = client.post(
            f"/api/documents/{uploaded['id']}/embeddings",
            headers=auth_headers(admin_token),
        )
        assert embedding_response.status_code == 200
        assert embedding_response.json()["embeddingStatus"] == "COMPLETED"

        chunks_response = client.get(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(employee_token),
        )
        assert chunks_response.status_code == 200
        chunks = chunks_response.json()
        assert len(chunks) > 1
        assert all(chunk["embeddingVector"] == [1.0, 0.5, 0.25] for chunk in chunks)
        assert len(batch_calls) == 1
        assert len(batch_calls[0]) == len(chunks)

        audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert audit_response.status_code == 200
        actions = {item["action"] for item in audit_response.json()}
        assert "DOCUMENT_EMBEDDED" in actions

        regenerated = client.post(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(admin_token),
        )
        assert regenerated.status_code == 201
        assert all(chunk["embeddingVector"] is None for chunk in regenerated.json())
        refreshed = client.get(f"/api/documents/{uploaded['id']}", headers=auth_headers(employee_token))
        assert refreshed.json()["embeddingStatus"] == "PENDING"


def test_document_embedding_generation_is_admin_only(monkeypatch) -> None:
    async def fake_generate_embedding(self: GeminiProvider, text: str) -> list[float]:
        return [1.0]

    monkeypatch.setattr(GeminiProvider, "generate_embedding", fake_generate_embedding)

    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")
        employee_token = register_and_login(client, "EMPLOYEE")
        approver_token = register_and_login(client, "APPROVER")
        uploaded = upload_document(client, admin_token).json()

        employee_response = client.post(
            f"/api/documents/{uploaded['id']}/embeddings",
            headers=auth_headers(employee_token),
        )
        assert employee_response.status_code == 403

        approver_response = client.post(
            f"/api/documents/{uploaded['id']}/embeddings",
            headers=auth_headers(approver_token),
        )
        assert approver_response.status_code == 403


def test_document_embeddings_require_existing_document_and_chunks(monkeypatch) -> None:
    async def fake_generate_embedding(self: GeminiProvider, text: str) -> list[float]:
        return [1.0]

    monkeypatch.setattr(GeminiProvider, "generate_embedding", fake_generate_embedding)

    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")
        missing_document_id = "00000000-0000-0000-0000-000000000000"

        missing_response = client.post(
            f"/api/documents/{missing_document_id}/embeddings",
            headers=auth_headers(admin_token),
        )
        assert missing_response.status_code == 404

        uploaded = upload_document(client, admin_token).json()
        no_chunks_response = client.post(
            f"/api/documents/{uploaded['id']}/embeddings",
            headers=auth_headers(admin_token),
        )
        assert no_chunks_response.status_code == 409


def test_document_embedding_failure_marks_document_failed(monkeypatch) -> None:
    async def fake_generate_embeddings(
        self: GeminiProvider,
        texts: list[str],
    ) -> list[list[float]]:
        raise RuntimeError("provider unavailable")

    monkeypatch.setattr(GeminiProvider, "generate_embeddings", fake_generate_embeddings)

    with TestClient(app) as client:
        admin_token = register_and_login(client, "ADMIN")
        employee_token = register_and_login(client, "EMPLOYEE")
        uploaded = upload_document(client, admin_token).json()
        chunk_response = client.post(
            f"/api/documents/{uploaded['id']}/chunks",
            headers=auth_headers(admin_token),
        )
        assert chunk_response.status_code == 201

        embedding_response = client.post(
            f"/api/documents/{uploaded['id']}/embeddings",
            headers=auth_headers(admin_token),
        )
        assert embedding_response.status_code == 502

        detail_response = client.get(
            f"/api/documents/{uploaded['id']}",
            headers=auth_headers(employee_token),
        )
        assert detail_response.status_code == 200
        assert detail_response.json()["embeddingStatus"] == "FAILED"

        audit_response = client.get("/api/audit-logs", headers=auth_headers(admin_token))
        assert audit_response.status_code == 200
        actions = {item["action"] for item in audit_response.json()}
        assert "DOCUMENT_EMBEDDING_FAILED" in actions
