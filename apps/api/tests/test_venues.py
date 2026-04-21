"""Venue-Endpoint Tests — Wave 2b.

Nutzt FastAPI TestClient mit gemockten Services.
Keine echten Supabase-Calls (Unit-Tests).
"""
from __future__ import annotations

import io
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth.schemas import UserContext
from app.main import app
from app.schemas.common import Pagination, UserRole
from app.schemas.venue import (
    VenueImportError,
    VenueImportResult,
    VenuePage,
    VenueRead,
)
from app.services.venue_service import VenueService

# ---------------------------------------------------------------------------
# Test-Fixtures & Konstanten
# ---------------------------------------------------------------------------

_USER_ID = uuid4()
_VENUE_ID = uuid4()
_OTHER_USER_ID = uuid4()

_MOCK_USER = UserContext(
    user_id=_USER_ID,
    email="test@touring.local",
    role=UserRole.USER,
)

_NOW = datetime(2026, 5, 1, 12, 0, 0)

_VENUE_READ = VenueRead(
    id=_VENUE_ID,
    user_id=_USER_ID,
    name="Klub Rote Sonne",
    address="Maximiliansplatz 5",
    city="München",
    country="DE",
    postal_code="80333",
    capacity=300,
    created_at=_NOW,
    updated_at=_NOW,
)

_VENUE_PAGE = VenuePage(
    items=[_VENUE_READ],
    pagination=Pagination(page=1, page_size=25, total=1),
)


def _make_client(mock_svc: VenueService) -> TestClient:
    """TestClient mit überschriebener Auth + Service-Dependency."""
    from app.auth.dependencies import get_current_user
    from app.routers.venues import _build_service

    app.dependency_overrides[get_current_user] = lambda: _MOCK_USER
    app.dependency_overrides[_build_service] = lambda: mock_svc
    return TestClient(app, raise_server_exceptions=True)


def _make_mock_svc() -> MagicMock:
    svc = MagicMock(spec=VenueService)
    svc.list_venues = AsyncMock()
    svc.get_venue = AsyncMock()
    svc.create_venue = AsyncMock()
    svc.update_venue = AsyncMock()
    svc.delete_venue = AsyncMock()
    svc.import_venues = AsyncMock()
    return svc


def _cleanup() -> None:
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# CRUD Happy-Path
# ---------------------------------------------------------------------------


def test_list_venues_success() -> None:
    svc = _make_mock_svc()
    svc.list_venues.return_value = _VENUE_PAGE
    client = _make_client(svc)
    try:
        resp = client.get("/venues")
        assert resp.status_code == 200
        data = resp.json()
        assert data["pagination"]["total"] == 1
        assert data["items"][0]["name"] == "Klub Rote Sonne"
        svc.list_venues.assert_called_once()
    finally:
        _cleanup()


def test_list_venues_search_filter_forwarded() -> None:
    """Search-Parameter wird korrekt an den Service weitergeleitet."""
    svc = _make_mock_svc()
    svc.list_venues.return_value = _VENUE_PAGE
    client = _make_client(svc)
    try:
        resp = client.get("/venues?search=Sonne&city=München&country=DE")
        assert resp.status_code == 200
        call_kwargs = svc.list_venues.call_args.kwargs
        assert call_kwargs["search"] == "Sonne"
        assert call_kwargs["city"] == "München"
        assert call_kwargs["country"] == "DE"
    finally:
        _cleanup()


def test_create_venue_success() -> None:
    svc = _make_mock_svc()
    svc.create_venue.return_value = _VENUE_READ
    client = _make_client(svc)
    try:
        payload: dict[str, Any] = {
            "name": "Klub Rote Sonne",
            "address": "Maximiliansplatz 5",
            "city": "München",
            "country": "DE",
            "capacity": 300,
        }
        resp = client.post("/venues", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Klub Rote Sonne"
        assert data["city"] == "München"
        svc.create_venue.assert_called_once()
        assert svc.create_venue.call_args.args[0] == _USER_ID
    finally:
        _cleanup()


def test_get_venue_success() -> None:
    svc = _make_mock_svc()
    svc.get_venue.return_value = _VENUE_READ
    client = _make_client(svc)
    try:
        resp = client.get(f"/venues/{_VENUE_ID}")
        assert resp.status_code == 200
        assert resp.json()["id"] == str(_VENUE_ID)
    finally:
        _cleanup()


def test_get_venue_not_found() -> None:
    """Fremde oder nicht-existente Venue → 404."""
    svc = _make_mock_svc()
    svc.get_venue.return_value = None
    client = _make_client(svc)
    try:
        resp = client.get(f"/venues/{uuid4()}")
        assert resp.status_code == 404
    finally:
        _cleanup()


def test_update_venue_success() -> None:
    updated = _VENUE_READ.model_copy(update={"capacity": 500})
    svc = _make_mock_svc()
    svc.update_venue.return_value = updated
    client = _make_client(svc)
    try:
        resp = client.patch(f"/venues/{_VENUE_ID}", json={"capacity": 500})
        assert resp.status_code == 200
        assert resp.json()["capacity"] == 500
        svc.update_venue.assert_called_once()
    finally:
        _cleanup()


def test_update_venue_not_found() -> None:
    svc = _make_mock_svc()
    svc.update_venue.return_value = None
    client = _make_client(svc)
    try:
        resp = client.patch(f"/venues/{uuid4()}", json={"capacity": 500})
        assert resp.status_code == 404
    finally:
        _cleanup()


def test_delete_venue_success() -> None:
    svc = _make_mock_svc()
    svc.delete_venue.return_value = True
    client = _make_client(svc)
    try:
        resp = client.delete(f"/venues/{_VENUE_ID}")
        assert resp.status_code == 204
    finally:
        _cleanup()


def test_delete_venue_not_found() -> None:
    """Fremde Venue → Service gibt False → 404."""
    svc = _make_mock_svc()
    svc.delete_venue.return_value = False
    client = _make_client(svc)
    try:
        resp = client.delete(f"/venues/{uuid4()}")
        assert resp.status_code == 404
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Unauthorized
# ---------------------------------------------------------------------------


def test_unauthorized_no_token() -> None:
    """Kein Bearer-Token → 401."""
    # Keine dependency_overrides → echte Auth-Prüfung
    client = TestClient(app, raise_server_exceptions=True)
    try:
        resp = client.get("/venues")
        assert resp.status_code == 401
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Import-Route
# ---------------------------------------------------------------------------


def test_import_csv_route_success() -> None:
    expected = VenueImportResult(total_rows=3, imported=3, failed=0)
    svc = _make_mock_svc()
    svc.import_venues.return_value = expected
    client = _make_client(svc)
    try:
        csv_bytes = (
            b"name,address,city,country\n"
            b"Club A,Str 1,Berlin,DE\n"
            b"Club B,Str 2,Hamburg,DE\n"
            b"Club C,Str 3,Köln,DE\n"
        )
        resp = client.post(
            "/venues/import",
            files={"file": ("venues.csv", io.BytesIO(csv_bytes), "text/csv")},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["imported"] == 3
        assert data["failed"] == 0
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# VenueService._parse_csv (Unit-Tests ohne Router)
# ---------------------------------------------------------------------------


def _make_svc_with_mock_repo() -> tuple[VenueService, MagicMock]:
    """VenueService mit gemocktem Repository."""
    repo = MagicMock()
    repo.import_bulk = AsyncMock()
    svc = VenueService(repo)  # type: ignore[arg-type]
    return svc, repo


def test_parse_csv_valid_three_rows() -> None:
    svc, _ = _make_svc_with_mock_repo()
    csv_content = (
        b"name,address,city,country\n"
        b"Club A,Hauptstr. 1,Berlin,DE\n"
        b"Club B,Nebenstr. 2,Hamburg,DE\n"
        b"Club C,Kirchstr. 3,Köln,DE\n"
    )
    rows, errors = svc._parse_csv(csv_content)
    assert len(rows) == 3
    assert len(errors) == 0
    assert rows[0].name == "Club A"
    assert rows[2].city == "Köln"


def test_parse_csv_missing_name_gives_error() -> None:
    """Zeile ohne 'name' → Pydantic-Validierungsfehler → errors=1."""
    svc, _ = _make_svc_with_mock_repo()
    csv_content = (
        b"name,address,city,country\n"
        b"Club A,Hauptstr. 1,Berlin,DE\n"
        b",Str. 2,Hamburg,DE\n"  # name fehlt
    )
    rows, errors = svc._parse_csv(csv_content)
    assert len(rows) == 1
    assert len(errors) == 1
    assert errors[0].row_number == 3


def test_parse_csv_german_column_names() -> None:
    """Deutsche Spaltennamen werden korrekt gemappt."""
    svc, _ = _make_svc_with_mock_repo()
    csv_content = (
        "Name,Adresse,Stadt,Land,Kapazität\n"
        "Klub X,Berliner Str. 5,Berlin,DE,500\n"
    ).encode("utf-8")
    rows, errors = svc._parse_csv(csv_content)
    assert len(errors) == 0
    assert len(rows) == 1
    assert rows[0].name == "Klub X"
    assert rows[0].capacity == 500


def test_parse_csv_case_insensitive_columns() -> None:
    """Spaltennamen sind case-insensitiv."""
    svc, _ = _make_svc_with_mock_repo()
    csv_content = (
        b"NAME,ADDRESS,CITY,COUNTRY\n"
        b"Club D,Str. 4,Dresden,DE\n"
    )
    rows, errors = svc._parse_csv(csv_content)
    assert len(rows) == 1
    assert rows[0].name == "Club D"


def test_parse_xlsx_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    """XLSX-Parsing mit gemocktem openpyxl."""
    import types

    # Minimaler openpyxl-Mock
    mock_ws = MagicMock()
    mock_ws.iter_rows.return_value = iter(
        [
            ("name", "address", "city", "country"),
            ("Klub Y", "Str. 7", "Frankfurt", "DE"),
        ]
    )
    mock_wb = MagicMock()
    mock_wb.active = mock_ws

    mock_openpyxl = types.ModuleType("openpyxl")
    mock_openpyxl.load_workbook = MagicMock(return_value=mock_wb)  # type: ignore[attr-defined]
    monkeypatch.setitem(__import__("sys").modules, "openpyxl", mock_openpyxl)

    svc, _ = _make_svc_with_mock_repo()
    fake_xlsx = b"\x00" * 16  # Dummy-Bytes (wird nicht wirklich geöffnet)
    rows, errors = svc._parse_xlsx(fake_xlsx)

    assert len(rows) == 1
    assert rows[0].name == "Klub Y"
    assert rows[0].city == "Frankfurt"
    assert len(errors) == 0


@pytest.mark.asyncio
async def test_import_venues_dry_run_no_db_call() -> None:
    """Dry-run schreibt nicht in die DB (repo.import_bulk wird nicht aufgerufen)."""
    svc, repo = _make_svc_with_mock_repo()
    csv_content = (
        b"name,address,city,country\n"
        b"Club A,Str. 1,Berlin,DE\n"
    )
    result = await svc.import_venues(_USER_ID, csv_content, "text/csv", dry_run=True)
    assert result.dry_run is True
    assert result.imported == 0
    repo.import_bulk.assert_not_called()
