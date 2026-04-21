"""Auth-Middleware und JWT-Verifikations-Tests.

Tokens werden lokal via python-jose erzeugt — kein echter Supabase-Call.
Die UserRepository-Dependency wird via app.dependency_overrides gemockt.
"""
import time
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app.config import get_settings
from app.main import app
from app.routers.users import _get_user_repo
from app.schemas.common import UserProfile, UserRole, UserTier

TEST_SECRET = "super-secret-test-key-min-32-chars!!"
TEST_USER_ID = str(uuid4())
TEST_EMAIL = "test@example.com"


def _make_token(
    user_id: str = TEST_USER_ID,
    email: str = TEST_EMAIL,
    secret: str = TEST_SECRET,
    exp_offset: int = 3600,
    role: str = "authenticated",
) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "aud": "authenticated",
        "exp": int(time.time()) + exp_offset,
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def _mock_repo(user_id: str = TEST_USER_ID, email: str = TEST_EMAIL) -> MagicMock:
    """Erstellt ein gefaktes UserRepository, das lokal auflöst."""
    repo = MagicMock()
    repo.get_or_create = AsyncMock(
        return_value=UserProfile(
            id=UUID(user_id),
            email=email,
            role=UserRole.USER,
            tier=UserTier.SOLO,
        )
    )
    return repo


@pytest.fixture(autouse=True)
def patch_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_JWT_SECRET", TEST_SECRET)
    get_settings.cache_clear()
    yield  # type: ignore[misc]
    get_settings.cache_clear()


@pytest.fixture()
def client_with_mock_repo() -> TestClient:
    mock = _mock_repo()

    async def override() -> MagicMock:
        return mock

    app.dependency_overrides[_get_user_repo] = override
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(_get_user_repo, None)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_valid_jwt_returns_200(client_with_mock_repo: TestClient) -> None:
    token = _make_token()
    resp = client_with_mock_repo.get("/api/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == TEST_EMAIL
    assert UUID(data["id"]) == UUID(TEST_USER_ID)


def test_missing_token_returns_401() -> None:
    with TestClient(app) as c:
        resp = c.get("/api/me")
    assert resp.status_code == 401


def test_expired_token_returns_401() -> None:
    token = _make_token(exp_offset=-3600)
    with TestClient(app) as c:
        resp = c.get("/api/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
    assert "abgelaufen" in resp.json()["detail"]


def test_manipulated_token_returns_401() -> None:
    token = _make_token()
    parts = token.split(".")
    # Signatur durch Müll ersetzen
    tampered = f"{parts[0]}.{parts[1]}.invalidsignaturexyz"
    with TestClient(app) as c:
        resp = c.get("/api/me", headers={"Authorization": f"Bearer {tampered}"})
    # Fallback versucht Supabase-REST, schlägt fehl (kein Server), daher 401
    assert resp.status_code == 401


def test_wrong_secret_returns_401() -> None:
    token = _make_token(secret="wrong-secret-entirely-different!!")
    with TestClient(app) as c:
        resp = c.get("/api/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
