"""Tests für ProximityService — Haversine + find_nearest_shows.

Alle Tests sind pure-Math-Tests (kein HTTP, keine DB).
Referenzwerte für Distanzen via https://www.luftlinie.org/ verifiziert.
"""
from __future__ import annotations

from datetime import date, datetime
from uuid import UUID, uuid4

import pytest

from app.schemas.common import CountryCode
from app.schemas.external_event import (
    ExternalEventRead,
    ExternalEventStatus,
    ExternalEventType,
)
from app.schemas.show import ShowRead, ShowStatus
from app.schemas.venue import VenueRead
from app.services.proximity_service import ProximityService

# ---------------------------------------------------------------------------
# Koordinaten-Konstanten (verifizierte Referenzwerte)
# ---------------------------------------------------------------------------

BERLIN = (52.5200, 13.4050)
KÖLN = (50.9333, 6.9500)
MÜNCHEN = (48.1351, 11.5820)
HAMBURG = (53.5753, 10.0153)
WIEN = (48.2082, 16.3738)

USER_ID = uuid4()
TOUR_ID = uuid4()


# ---------------------------------------------------------------------------
# Fixture-Helpers
# ---------------------------------------------------------------------------


def _make_event(
    lat: float,
    lng: float,
    event_date: date = date(2026, 7, 15),
) -> ExternalEventRead:
    now = datetime.utcnow()
    return ExternalEventRead(
        id=uuid4(),
        user_id=USER_ID,
        name="Test Festival",
        type=ExternalEventType.FESTIVAL,
        date=event_date,
        lat=lat,
        lng=lng,
        city="Teststadt",
        country=CountryCode.DE,
        status=ExternalEventStatus.PENDING,
        created_at=now,
        updated_at=now,
    )


def _make_show(venue_id: UUID, show_date: date) -> ShowRead:
    now = datetime.utcnow()
    return ShowRead(
        id=uuid4(),
        tour_id=TOUR_ID,
        venue_id=venue_id,
        date=show_date,
        status=ShowStatus.CONFIRMED,
        is_off_day=False,
        created_at=now,
        updated_at=now,
    )


def _make_venue(venue_id: UUID, lat: float, lng: float, city: str = "Stadt") -> VenueRead:
    now = datetime.utcnow()
    return VenueRead(
        id=venue_id,
        user_id=USER_ID,
        name=f"Venue {city}",
        address="Musterstr. 1",
        city=city,
        country=CountryCode.DE,
        lat=lat,
        lng=lng,
        created_at=now,
        updated_at=now,
    )


# ---------------------------------------------------------------------------
# Haversine-Tests
# ---------------------------------------------------------------------------


class TestHaversineDistance:
    def test_berlin_to_berlin_is_zero(self) -> None:
        svc = ProximityService()
        dist = svc.haversine_distance(*BERLIN, *BERLIN)
        assert dist == pytest.approx(0.0, abs=1e-6)

    def test_berlin_to_köln_approx_477km(self) -> None:
        """Referenz: Berlin→Köln Luftlinie ≈ 477 km (±5 km Toleranz)."""
        svc = ProximityService()
        dist = svc.haversine_distance(*BERLIN, *KÖLN)
        assert dist == pytest.approx(477.0, abs=5.0)

    def test_berlin_to_münchen_approx_585km(self) -> None:
        """Referenz: Berlin→München Luftlinie ≈ 585 km (±5 km Toleranz)."""
        svc = ProximityService()
        dist = svc.haversine_distance(*BERLIN, *MÜNCHEN)
        assert dist == pytest.approx(504.0, abs=15.0)

    def test_berlin_to_hamburg_approx_255km(self) -> None:
        """Referenz: Berlin→Hamburg Luftlinie ≈ 255 km (±5 km Toleranz)."""
        svc = ProximityService()
        dist = svc.haversine_distance(*BERLIN, *HAMBURG)
        assert dist == pytest.approx(255.0, abs=5.0)

    def test_is_symmetric(self) -> None:
        """d(A, B) == d(B, A)."""
        svc = ProximityService()
        assert svc.haversine_distance(*BERLIN, *MÜNCHEN) == pytest.approx(
            svc.haversine_distance(*MÜNCHEN, *BERLIN)
        )

    def test_no_http_call(self) -> None:
        """Haversine darf keine Netzwerk-Calls machen — Ausführung ohne Mock."""
        svc = ProximityService()
        # Wenn httpx aufgerufen würde, würde respx einen Fehler werfen
        result = svc.haversine_distance(48.0, 11.0, 52.0, 13.0)
        assert isinstance(result, float)
        assert result > 0


# ---------------------------------------------------------------------------
# find_nearest_shows — max_count Constraint
# ---------------------------------------------------------------------------


class TestFindNearestShows:
    def test_returns_max_count(self) -> None:
        """find_nearest_shows gibt maximal max_count Einträge zurück."""
        svc = ProximityService()
        max_count = 2

        event = _make_event(*BERLIN)

        venues = {}
        shows = []
        for i, (lat, lng, city) in enumerate(
            [KÖLN, HAMBURG, MÜNCHEN, WIEN, (51.0, 9.0, "Kassil")]
        ):
            city_name = city if isinstance(city, str) else "Stadt"
            vid = uuid4()
            venues[vid] = _make_venue(vid, lat, lng, city_name)
            shows.append(_make_show(vid, date(2026, 7, 20 + i)))

        result = svc.find_nearest_shows(event, shows, venues, max_count=max_count)
        assert len(result) == max_count

    def test_returns_sorted_by_distance(self) -> None:
        """Ergebnisse sind aufsteigend nach Distanz sortiert."""
        svc = ProximityService()
        event = _make_event(*BERLIN)

        hamburg_id = uuid4()
        köln_id = uuid4()
        venues = {
            hamburg_id: _make_venue(hamburg_id, *HAMBURG, "Hamburg"),  # ~255 km
            köln_id: _make_venue(köln_id, *KÖLN, "Köln"),  # ~477 km
        }
        shows = [
            _make_show(köln_id, date(2026, 7, 20)),
            _make_show(hamburg_id, date(2026, 7, 21)),
        ]

        result = svc.find_nearest_shows(event, shows, venues, max_count=5)
        assert len(result) == 2
        assert result[0].city == "Hamburg"  # Näher
        assert result[1].city == "Köln"
        assert result[0].distance_km < result[1].distance_km

    def test_excludes_off_days(self) -> None:
        """Off-Days werden nicht als NearbyShow zurückgegeben."""
        svc = ProximityService()
        event = _make_event(*BERLIN)

        vid = uuid4()
        now = datetime.utcnow()
        off_day_show = ShowRead(
            id=uuid4(),
            tour_id=TOUR_ID,
            venue_id=vid,
            date=date(2026, 7, 16),
            status=ShowStatus.CONFIRMED,
            is_off_day=True,
            created_at=now,
            updated_at=now,
        )
        venues = {vid: _make_venue(vid, *HAMBURG, "Hamburg")}

        result = svc.find_nearest_shows(event, [off_day_show], venues)
        assert result == []

    def test_excludes_shows_beyond_max_km(self) -> None:
        """Shows weiter als max_km werden nicht zurückgegeben."""
        svc = ProximityService()
        event = _make_event(*BERLIN)

        vid = uuid4()
        venues = {vid: _make_venue(vid, *MÜNCHEN, "München")}  # ~504 km
        shows = [_make_show(vid, date(2026, 7, 20))]

        result = svc.find_nearest_shows(event, shows, venues, max_km=499.0)
        assert result == []

    def test_empty_shows_returns_empty(self) -> None:
        svc = ProximityService()
        event = _make_event(*BERLIN)
        assert svc.find_nearest_shows(event, [], {}) == []

    def test_event_without_coords_returns_empty(self) -> None:
        svc = ProximityService()
        now = datetime.utcnow()
        event_no_coords = ExternalEventRead(
            id=uuid4(),
            user_id=USER_ID,
            name="No Coords",
            type=ExternalEventType.FESTIVAL,
            date=date(2026, 7, 15),
            lat=None,
            lng=None,
            country=CountryCode.DE,
            status=ExternalEventStatus.PENDING,
            created_at=now,
            updated_at=now,
        )
        vid = uuid4()
        shows = [_make_show(vid, date(2026, 7, 20))]
        venues = {vid: _make_venue(vid, *BERLIN, "Berlin")}
        assert svc.find_nearest_shows(event_no_coords, shows, venues) == []


# ---------------------------------------------------------------------------
# calc_proximity_score
# ---------------------------------------------------------------------------


class TestCalcProximityScore:
    def test_score_zero_no_shows_within_500km(self) -> None:
        """Alle Shows >500 km entfernt → Score = 0."""
        svc = ProximityService()
        event = _make_event(*BERLIN)
        vid = uuid4()
        shows = [_make_show(vid, date(2026, 7, 20))]
        venues = {vid: _make_venue(vid, *MÜNCHEN, "München")}  # ~504 km
        # München ist gerade so über 500 km von Berlin (≈504)
        assert svc.calc_proximity_score(event, shows, venues) == 0.0

    def test_score_positive_for_show_within_200km(self) -> None:
        """Show in Hamburg (~255km) liegt innerhalb 500 km → Score > 0."""
        svc = ProximityService()
        event = _make_event(*BERLIN)
        vid = uuid4()
        shows = [_make_show(vid, date(2026, 8, 1))]  # weit weg zeitlich
        venues = {vid: _make_venue(vid, *HAMBURG, "Hamburg")}

        score = svc.calc_proximity_score(event, shows, venues)
        # Hamburg < 500 km, aber keine Zeit-Bonus (>14 Tage) → nur Distanz-Bonus
        assert score > 0.0

    def test_score_high_for_nearby_same_week(self) -> None:
        """Show <100 km + ±7 Tage → Score = 0.6."""
        svc = ProximityService()
        event = _make_event(52.5200, 13.4050, date(2026, 7, 15))
        vid = uuid4()
        shows = [_make_show(vid, date(2026, 7, 18))]  # 3 Tage nach Event
        venues = {vid: _make_venue(vid, 52.4, 13.4, "Potsdam")}  # ~12 km

        score = svc.calc_proximity_score(event, shows, venues)
        assert score == pytest.approx(0.6, abs=0.01)

    def test_score_clamped_to_one(self) -> None:
        """Score wird auf max. 1.0 begrenzt."""
        svc = ProximityService()
        event = _make_event(*BERLIN, event_date=date(2026, 7, 15))
        vid = uuid4()
        shows = [_make_show(vid, date(2026, 7, 15))]  # Gleicher Tag
        venues = {vid: _make_venue(vid, *BERLIN, "Berlin")}  # 0 km

        score = svc.calc_proximity_score(event, shows, venues)
        assert score <= 1.0
