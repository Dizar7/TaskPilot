import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_does_not_store_plain_text() -> None:
    password = "password123"

    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("wrong-password", password_hash)


def test_access_token_can_be_decoded() -> None:
    token = create_access_token(subject="user-id", extra_claims={"role": "EMPLOYEE"})

    payload = decode_access_token(token)

    assert payload is not None
    assert payload["sub"] == "user-id"
    assert payload["role"] == "EMPLOYEE"


@pytest.mark.parametrize("secret", ["", "change-me", "change-me-in-local-env", "x" * 31])
def test_settings_reject_weak_jwt_secrets(secret) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, jwt_secret_key=secret)


def test_settings_require_jwt_secret(monkeypatch) -> None:
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_accept_long_jwt_secret() -> None:
    settings = Settings(_env_file=None, jwt_secret_key="test-only-signing-secret-0123456789")
    assert settings.jwt_secret_key == "test-only-signing-secret-0123456789"
