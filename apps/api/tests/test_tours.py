"""Tour-Endpoint Tests — Wave 2c.

Nutzt FastAPI TestClient mit gemockten Services.
Keine echten Supabase-Calls (Unit-Tests).
"""
from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth.schemas import UserContext
from app.main import app
from app.schemas.common import Pagination, UserRole
from app.schemas.tour import (
    TourCreate,
    TourRead,
    TourStatus,
    TourSummary,
    TourSummaryPage,
    TourUpdate,
    TransportMode,
)
from app.schemas.tour_parameters import ConstraintTier, TourParameters
from app.services.tour_service import TourService

# ---------------------------------------------------------------------------
# Test-Fixtures & Helpers
# ---------------------------------------------------------------------------

_USER_ID = uuid4()
_TOUR_ID = uuid4()

_MOCK_USER = UserContext(
    user_id=_USER_ID,
    email="test@touring.local",
    role=UserRole.USER,
)

_NOW = datetime(2026, 5, 1, 12, 0, 0)

_TOUR_READ = TourRead(
    id=_TOUR_ID,
    user_id=_USER_ID,
    name="Frühlingstour 2026",
    artist="Max Muster",
    start_date=date(2026, 5, 1),
    end_date=date(2026, 6, 30),
    transport_mode=TransportMode.SPRINTER,
    travel_party_size=4,
    has_double_driver=False,
    status=TourStatus.DRAFT,
    must_play_cities=["Berlin", "Hamburg"],
    created_at=_NOW,
    updated_at=_NOW,
)

_TOUR_SUMMARY = TourSummary(
    id=_TOUR_ID,
    name="Frühlingstour 2026",
    artist="Max Muster",
    start_date=date(2026, 5, 1),
    end_date=date(2026, 6, 30),
    status=TourStatus.DRAFT,
    show_count=0,
)


def _make_client(mock_svc: TourService) -> TestClient:
    """Baut TestClient mit überschriebener Auth + Service-Dependency."""
    from app.auth.dependencies import get_current_user
    from app.dependencies import get_supabase_client
    from app.routers.tours import _get_service

    app.dependency_overrides[get_current_user] = lambda: _MOCK_USER
    app.dependency_overrides[_get_service] = lambda: mock_svc
    client = TestClient(app, raise_server_exceptions=True)
    return client


def _make_mock_svc() -> MagicMock:
    svc = MagicMock(spec=TourService)
    # Alle async-Methoden mit AsyncMock belegen
    svc.list_tours = AsyncMock()
    svc.get_tour = AsyncMock()
    svc.create_tour = AsyncMock()
    svc.update_tour = AsyncMock()
    svc.delete_tour = AsyncMock()
    svc.update_parameters = AsyncMock()
    svc.get_tour_summary = AsyncMock()
    svc.validate_parameters = MagicMock(return_value=[])
    return svc


def _cleanup() -> None:
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Test: Tour anlegen + abrufen
# ---------------------------------------------------------------------------


def test_create_tour_success() -> None:
    svc = _make_mock_svc()
    svc.create_tour.return_value = _TOUR_READ

    client = _make_client(svc)
    try:
        payload = {
            "name": "Frühlingstour 2026",
            "artist": "Max Muster",
            "start_date": "2026-05-01",
            "end_date": "2026-06-30",
            "transport_mode": "sprinter",
        }
        resp = client.post("/tours", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Frühlingstour 2026"
        assert data["artist"] == "Max Muster"
        assert data["status"] == "draft"

        svc.create_tour.assert_called_once()
        call_args = svc.create_tour.call_args
        assert call_args.args[0] == _USER_ID
    finally:
        _cleanup()


def test_get_tour_success() -> None:
    svc = _make_mock_svc()
    svc.get_tour.return_value = _TOUR_READ

    client = _make_client(svc)
    try:
        resp = client.get(f"/tours/{_TOUR_ID}")
        assert resp.status_code == 200
        assert resp.json()["id"] == str(_TOUR_ID)
    finally:
        _cleanup()


def test_get_tour_not_found() -> None:
    from fastapi import HTTPException

    svc = _make_mock_svc()
    svc.get_tour.side_effect = HTTPException(status_code=404, detail="Tour nicht gefunden.")

    client = _make_client(svc)
    try:
        resp = client.get(f"/tours/{uuid4()}")
        assert resp.status_code == 404
    finally:
        _cleanup()


def test_list_tours_paginated() -> None:
    svc = _make_mock_svc()
    svc.list_tours.return_value = TourSummaryPage(
        items=[_TOUR_SUMMARY],
        pagination=Pagination(page=1, page_size=25, total=1),
    )

    client = _make_client(svc)
    try:
        resp = client.get("/tours?page=1&page_size=25")
        assert resp.status_code == 200
        body = resp.json()
        assert body["pagination"]["total"] == 1
        assert len(body["items"]) == 1
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Test: Update Parameters → TourParameters validiert
# ---------------------------------------------------------------------------


def test_update_parameters_success() -> None:
    svc = _make_mock_svc()
    svc.get_tour.return_value = _TOUR_READ
    svc.update_parameters.return_value = _TOUR_READ
    svc.validate_parameters.return_value = []

    client = _make_client(svc)
    try:
        params = {
            "start_date": "2026-05-01",
            "end_date": "2026-06-30",
            "mandatory_cities": ["Berlin"],
            "max_drive_hours_per_day": 9.0,
            "vehicle_type": "sprinter",
            "driver_count": 1,
            "crew_size": 4,
        }
        resp = client.put(f"/tours/{_TOUR_ID}/parameters", json=params)
        assert resp.status_code == 200
        body = resp.json()
        assert "warnings" in body
        assert body["warnings"] == []
        svc.update_parameters.assert_called_once()
    finally:
        _cleanup()


def test_update_parameters_with_warnings() -> None:
    """Warnings werden zurückgegeben, kein Hard-Fail."""
    svc = _make_mock_svc()
    svc.get_tour.return_value = _TOUR_READ
    svc.update_parameters.return_value = _TOUR_READ
    svc.validate_parameters.return_value = [
        "Startdatum liegt in der Vergangenheit."
    ]

    client = _make_client(svc)
    try:
        params = {
            "start_date": "2025-01-01",  # Vergangenheit
            "end_date": "2025-03-31",
            "vehicle_type": "sprinter",
            "driver_count": 1,
            "crew_size": 4,
        }
        resp = client.put(f"/tours/{_TOUR_ID}/parameters", json=params)
        assert resp.status_code == 200
        assert "Startdatum liegt in der Vergangenheit." in resp.json()["warnings"]
    finally:
        _cleanup()


def test_update_parameters_invalid_422() -> None:
    """Ungültige TourParameters → Pydantic V2 wirft 422."""
    svc = _make_mock_svc()
    client = _make_client(svc)
    try:
        invalid_params = {
            "start_date": "2026-07-01",
            "end_date": "2026-05-01",  # vor start_date
            "vehicle_type": "sprinter",
            "driver_count": 1,
            "crew_size": 4,
        }
        resp = client.put(f"/tours/{_TOUR_ID}/parameters", json=invalid_params)
        assert resp.status_code == 422
        detail = resp.json()["detail"]
        assert any("end_date" in str(item) for item in detail)
    finally:
        _cleanup()


def test_update_parameters_invalid_car_double_driver_422() -> None:
    """PKW + Double-Driver ist verboten → 422."""
    svc = _make_mock_svc()
    client = _make_client(svc)
    try:
        invalid_params = {
            "start_date": "2026-05-01",
            "end_date": "2026-06-30",
            "vehicle_type": "car",
            "driver_count": 2,  # Ungültig für PKW
            "crew_size": 2,
        }
        resp = client.put(f"/tours/{_TOUR_ID}/parameters", json=invalid_params)
        assert resp.status_code == 422
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Test: Delete Tour → cascaded Shows weg (im Mock simuliert)
# ---------------------------------------------------------------------------


def test_delete_tour_success() -> None:
    svc = _make_mock_svc()
    svc.get_tour.return_value = _TOUR_READ
    svc.delete_tour.return_value = None

    client = _make_client(svc)
    try:
        resp = client.delete(f"/tours/{_TOUR_ID}")
        assert resp.status_code == 204
        svc.delete_tour.assert_called_once_with(_USER_ID, _TOUR_ID)
    finally:
        _cleanup()


def test_delete_tour_not_found() -> None:
    from fastapi import HTTPException

    svc = _make_mock_svc()
    svc.delete_tour.side_effect = HTTPException(status_code=404, detail="Tour nicht gefunden.")

    client = _make_client(svc)
    try:
        resp = client.delete(f"/tours/{uuid4()}")
        assert resp.status_code == 404
    finally:
        _cleanup()


# ---------------------------------------------------------------------------
# Test: TourParameters-Schema direkt (Unit-Tests ohne HTTP)
# ---------------------------------------------------------------------------


def test_tour_parameters_valid() -> None:
    params = TourParameters(
        start_date=date(2026, 5, 1),
        end_date=date(2026, 6, 30),
        mandatory_cities=["Berlin", "München"],
        max_drive_km_per_day=450,
        max_drive_hours_per_day=9.0,
        vehicle_type="sprinter",
        driver_count=1,
        crew_size=4,
    )
    assert params.mandatory_cities == ["Berlin", "München"]
    assert params.effective_max_drive_hours() == 9.0


def test_tour_parameters_double_driver_multiplies_hours() -> None:
    params = TourParameters(
        start_date=date(2026, 5, 1),
        end_date=date(2026, 6, 30),
        vehicle_type="sprinter",
        driver_count=2,
        crew_size=4,
        max_drive_hours_per_day=9.0,
    )
    assert params.effective_max_drive_hours() == 18.0


def test_tour_parameters_end_before_start_raises() -> None:
    import pydantic

    with pytest.raises(pydantic.ValidationError) as exc_info:
        TourParameters(
            start_date=date(2026, 6, 30),
            end_date=date(2026, 5, 1),
            vehicle_type="sprinter",
            driver_count=1,
            crew_size=4,
        )
    assert "end_date" in str(exc_info.value)


def test_tour_parameters_negative_weight_raises() -> None:
    import pydantic

    with pytest.raises(pydantic.ValidationError):
        TourParameters(
            start_date=date(2026, 5, 1),
            end_date=date(2026, 6, 30),
            vehicle_type="sprinter",
            driver_count=1,
            crew_size=4,
            constraint_weights={"revenue": -1.0},
        )


def test_tour_parameters_json_serializable() -> None:
    """TourParameters muss JSON-serialisierbar sein (für JSONB in DB)."""
    params = TourParameters(
        start_date=date(2026, 5, 1),
        end_date=date(2026, 6, 30),
        vehicle_type="nightliner",
        driver_count=1,
        crew_size=8,
    )
    serialized = params.model_dump_json()
    parsed = json.loads(serialized)
    assert parsed["vehicle_type"] == "nightliner"
    assert parsed["crew_size"] == 8


# ---------------------------------------------------------------------------
# Test: validate_parameters (Service-Unit-Test)
# ---------------------------------------------------------------------------


def test_validate_parameters_warns_past_start() -> None:
    from app.repositories.tour_repository import TourRepository

    svc = TourService(MagicMock(spec=TourRepository))
    params = TourParameters(
        start_date=date(2020, 1, 1),
        end_date=date(2020, 3, 31),
        vehicle_type="sprinter",
        driver_count=1,
        crew_size=4,
    )
    warnings = svc.validate_parameters(params)
    assert any("Vergangenheit" in w for w in warnings)


def test_validate_parameters_warns_too_many_mandatory_cities() -> None:
    from app.repositories.tour_repository import TourRepository

    svc = TourService(MagicMock(spec=TourRepository))
    params = TourParameters(
        start_date=date(2026, 5, 1),
        end_date=date(2026, 5, 3),  # 3 Tage
        mandatory_cities=["A", "B", "C", "D", "E"],  # 5 Städte > 3 Tage
        vehicle_type="sprinter",
        driver_count=1,
        crew_size=4,
    )
    warnings = svc.validate_parameters(params)
    assert any("Pflichtstädte" in w for w in warnings)
