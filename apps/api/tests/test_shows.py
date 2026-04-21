"""Show-Endpoint Tests — Wave 2c.

Nutzt FastAPI TestClient mit gemockten Services.
Keine echten Supabase-Calls (Unit-Tests).
"""
from __future__ import annotations

from datetime import date, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.auth.schemas import UserContext
from app.main import app
from app.schemas.alert import AlertRead, AlertSeverity, AlertStatus, AlertType
from app.schemas.common import Pagination, UserRole
from app.schemas.show import ShowCreate, ShowPage, ShowRead, ShowStatus
from app.services.show_service import ShowService, _haversine

# ---------------------------------------------------------------------------
# Test-Fixtures
# ---------------------------------------------------------------------------

_USER_ID = uuid4()
_TOUR_ID = uuid4()
_VENUE_ID = uuid4()
_SHOW_ID = uuid4()

_MOCK_USER = UserContext(
    user_id=_USER_ID,
    email="test@touring.local",
    role=UserRole.USER,
)

_NOW = datetime(2026, 5, 10, 18, 0, 0)

_SHOW_READ = ShowRead(
    id=_SHOW_ID,
    tour_id=_TOUR_ID,
    venue_id=_VENUE_ID,
    date=date(2026, 5, 15),
    status=ShowStatus.TENTATIVE,
    is_off_day=False,
    created_at=_NOW,
    updated_at=_NOW,
)

_RADIUS_ALERT = AlertRead(
    id="00000000-0000-0000-0000-000000000000",  # type: ignore[arg-type]
    tour_id=_TOUR_ID,
    type=AlertType.RADIUS_CONFLICT,
    severity=AlertSeverity.WARNING,
    message="Radius-Konflikt: Hamburg verstößt gegen 150-km-Klausel.",
    status=AlertStatus.OPEN,
    created_at=_NOW,  # type: ignore[arg-type]
)


def _make_client(mock_svc: ShowService) -> TestClient:
    from app.auth.dependencies import get_current_user
    from app.routers.shows import _get_service

    app.dependency_overrides[get_current_user] = lambda: _MOCK_USER
    app.dependency_overrides[_get_service] = lambda: mock_svc
    return TestClient(app, raise_server_exceptions=True)


def _make_mock_svc() -> MagicMock:
    svc = MagicMock(spec=ShowService)
    svc.list_shows = AsyncMock()
    svc.get_show = AsyncMock()
    svc.create_show = AsyncMock()
    svc.update_show = AsyncMock()
    svc.delete_show = AsyncMock()
    svc.get_shows_for_tour = AsyncMock()
    svc.check_radius_conflicts = AsyncMock()
    svc.validate_date_conflict = AsyncMock()
    return svc


def _cleanup() -> None:
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Test: Create Show auf bestehende Tour + Venue
# ---------------------------------------------------------------------------


def test_create_show_success_no_conflicts() -> None:
    svc = _make_mock_svc()
    svc.create_show.return_value = (_SHOW_READ, [])

    client = _make_client(svc)
    try:
        payload = {
            "tour_id": str(_TOUR_ID),
            "venue_id": str(_VENUE_ID),
            "date": "2026-05-15",
        }
        resp = client.post("/shows", json=payload)
        assert resp.status_code == 201
        body = resp.json()
        assert body["tour_id"] == str(_TOUR_ID)
        assert body["venue_id"] == str(_VENUE_ID)
        assert body["alerts"] == []
    finally:
        _cleanup()


def test_create_show_with_off_day_flag() -> None:
    off_day_show = ShowRead(
        id=uuid4(),
        tour_id=_TOUR_ID,
        date=date(2026, 5, 21),
        is_off_day=True,
        status=ShowStatus.CONFIRMED,
        created_at=_NOW,
        updated_at=_NOW,
    )
    svc = _make_mock_svc()
    svc.create_show.return_value = (off_day_show, [])

    client = _make_client(svc)
    try:
        payload = {
            "tour_id": str(_TOUR_ID),
            "date": "2026-05-21",
            "is_off_day": True,
            "off_day_reason": "weekly_rest",
        }
        resp = client.post("/shows", json=payload)
        assert resp.status_code == 201
        assert resp.json()["is_off_day"] is True
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Test: Radius-Konflikt → Alert-Objekt zurück
# ---------------------------------------------------------------------------


def test_create_show_radius_conflict_returns_alert() -> None:
    """Show wird gespeichert, aber Alert wird zurückgegeben (non-blocking)."""
    svc = _make_mock_svc()
    svc.create_show.return_value = (_SHOW_READ, [_RADIUS_ALERT])

    client = _make_client(svc)
    try:
        payload = {
            "tour_id": str(_TOUR_ID),
            "venue_id": str(_VENUE_ID),
            "date": "2026-05-15",
        }
        resp = client.post("/shows", json=payload)
        assert resp.status_code == 201
        body = resp.json()
        assert len(body["alerts"]) == 1
        alert = body["alerts"][0]
        assert alert["type"] == "radius_conflict"
        assert alert["severity"] == "warning"
        assert "Radius-Konflikt" in alert["message"]
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Test: Datum bereits belegt → Konflikt erkannt
# ---------------------------------------------------------------------------


def test_create_show_date_conflict_raises_409() -> None:
    svc = _make_mock_svc()
    svc.create_show.side_effect = HTTPException(
        status_code=409,
        detail="In der Tour ist am 2026-05-15 bereits eine Show oder ein Off-Day eingetragen.",
    )

    client = _make_client(svc)
    try:
        payload = {
            "tour_id": str(_TOUR_ID),
            "venue_id": str(_VENUE_ID),
            "date": "2026-05-15",
        }
        resp = client.post("/shows", json=payload)
        assert resp.status_code == 409
        assert "bereits" in resp.json()["detail"]
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Test: Show abrufen / 404
# ---------------------------------------------------------------------------


def test_get_show_success() -> None:
    svc = _make_mock_svc()
    svc.get_show.return_value = _SHOW_READ

    client = _make_client(svc)
    try:
        resp = client.get(f"/shows/{_SHOW_ID}")
        assert resp.status_code == 200
        assert resp.json()["id"] == str(_SHOW_ID)
    finally:
        _cleanup()


def test_get_show_not_found() -> None:
    svc = _make_mock_svc()
    svc.get_show.side_effect = HTTPException(status_code=404, detail="Show nicht gefunden.")

    client = _make_client(svc)
    try:
        resp = client.get(f"/shows/{uuid4()}")
        assert resp.status_code == 404
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Test: Alle Shows einer Tour (by-tour)
# ---------------------------------------------------------------------------


def test_get_shows_for_tour() -> None:
    shows = [
        ShowRead(
            id=uuid4(),
            tour_id=_TOUR_ID,
            date=date(2026, 5, d),
            status=ShowStatus.TENTATIVE,
            is_off_day=False,
            created_at=_NOW,
            updated_at=_NOW,
        )
        for d in [10, 12, 15]
    ]
    svc = _make_mock_svc()
    svc.get_shows_for_tour.return_value = shows

    client = _make_client(svc)
    try:
        resp = client.get(f"/shows/by-tour/{_TOUR_ID}")
        assert resp.status_code == 200
        body = resp.json()
        assert len(body) == 3
        # Sortierung: aufsteigend nach Datum
        dates = [item["date"] for item in body]
        assert dates == sorted(dates)
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Test: Show löschen
# ---------------------------------------------------------------------------


def test_delete_show_success() -> None:
    svc = _make_mock_svc()
    svc.delete_show.return_value = None

    client = _make_client(svc)
    try:
        resp = client.delete(f"/shows/{_SHOW_ID}")
        assert resp.status_code == 204
        svc.delete_show.assert_called_once_with(_USER_ID, _SHOW_ID)
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Test: Haversine-Funktion (Unit-Test)
# ---------------------------------------------------------------------------


def test_haversine_berlin_hamburg() -> None:
    """Berlin → Hamburg: ca. 255 km Luftlinie."""
    dist = _haversine(52.5200, 13.4050, 53.5753, 10.0153)
    assert 250 < dist < 260


def test_haversine_same_point_zero() -> None:
    dist = _haversine(48.1351, 11.5820, 48.1351, 11.5820)
    assert dist == pytest.approx(0.0, abs=0.001)


# ---------------------------------------------------------------------------
# Test: validate_date_conflict (Service-Unit-Test)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_validate_date_conflict_returns_true_when_occupied() -> None:
    from app.repositories.show_repository import ShowRepository

    mock_repo = MagicMock(spec=ShowRepository)
    mock_repo.is_date_occupied = AsyncMock(return_value=True)

    svc = ShowService(mock_repo)
    show_data = ShowCreate(tour_id=_TOUR_ID, date=date(2026, 5, 15))
    result = await svc.validate_date_conflict(_USER_ID, show_data)
    assert result is True


@pytest.mark.asyncio
async def test_validate_date_conflict_returns_false_when_free() -> None:
    from app.repositories.show_repository import ShowRepository

    mock_repo = MagicMock(spec=ShowRepository)
    mock_repo.is_date_occupied = AsyncMock(return_value=False)

    svc = ShowService(mock_repo)
    show_data = ShowCreate(tour_id=_TOUR_ID, date=date(2026, 5, 20))
    result = await svc.validate_date_conflict(_USER_ID, show_data)
    assert result is False


# ---------------------------------------------------------------------------
# Test: check_radius_conflicts (Service-Unit-Test mit Mock-Repo)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_check_radius_conflicts_no_venue_returns_empty() -> None:
    from app.repositories.show_repository import ShowRepository

    mock_repo = MagicMock(spec=ShowRepository)
    svc = ShowService(mock_repo)

    show_data = ShowCreate(tour_id=_TOUR_ID, date=date(2026, 5, 15))  # venue_id=None
    alerts = await svc.check_radius_conflicts(_USER_ID, show_data)
    assert alerts == []


@pytest.mark.asyncio
async def test_check_radius_conflicts_returns_alert_when_within_radius() -> None:
    """Simuliert Venue mit 150-km-Klausel und nahe liegende Show."""
    from app.repositories.show_repository import ShowRepository

    mock_repo = MagicMock(spec=ShowRepository)

    other_venue_id = uuid4()
    other_show_id = uuid4()

    # Supabase-Client-Mock
    venue_data = {
        "id": str(_VENUE_ID),
        "city": "Hamburg",
        "lat": 53.5753,
        "lng": 10.0153,
        "radius_clause_km": 150,
        "radius_clause_days_before": 7,
        "radius_clause_days_after": 7,
    }
    other_venue_data = {
        "id": str(other_venue_id),
        "city": "Bremen",
        "lat": 53.0793,
        "lng": 8.8017,
    }

    # Nahe Show (Bremen → Hamburg: ~100 km)
    other_show = ShowRead(
        id=other_show_id,
        tour_id=_TOUR_ID,
        venue_id=other_venue_id,
        date=date(2026, 5, 12),
        status=ShowStatus.TENTATIVE,
        is_off_day=False,
        created_at=_NOW,
        updated_at=_NOW,
    )

    # Mock für Supabase-Raw-Client-Calls (Venue-Lookup)
    venue_resp = MagicMock()
    venue_resp.data = venue_data

    other_venue_resp = MagicMock()
    other_venue_resp.data = other_venue_data

    # Supabase-Chain-Mock (table → select → eq → single → execute)
    def _make_chain(final_resp: MagicMock) -> MagicMock:
        chain = MagicMock()
        chain.select.return_value = chain
        chain.eq.return_value = chain
        chain.neq.return_value = chain
        chain.single.return_value = chain
        chain.execute = AsyncMock(return_value=final_resp)
        return chain

    venue_table_mock = _make_chain(venue_resp)
    other_venue_table_mock = _make_chain(other_venue_resp)

    call_count = 0

    def table_side_effect(name: str) -> MagicMock:
        nonlocal call_count
        call_count += 1
        if name == "venues":
            return venue_table_mock if call_count == 1 else other_venue_table_mock
        return MagicMock()

    mock_repo._db = MagicMock()
    mock_repo._db.table.side_effect = table_side_effect
    mock_repo.find_shows_near_venue = AsyncMock(return_value=[other_show])

    svc = ShowService(mock_repo)
    show_data = ShowCreate(
        tour_id=_TOUR_ID,
        venue_id=_VENUE_ID,
        date=date(2026, 5, 15),
    )
    alerts = await svc.check_radius_conflicts(_USER_ID, show_data)

    assert len(alerts) == 1
    alert = alerts[0]
    assert alert.type == AlertType.RADIUS_CONFLICT
    assert alert.severity == AlertSeverity.WARNING
    assert "Hamburg" in alert.message or "Bremen" in alert.message
