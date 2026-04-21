"""ProximityService — Geographische Nähe + Radius-Konflikt-Erkennung.

Alle Berechnungen sind pure Math (kein HTTP-Call, deterministisch, testbar).
Haversine als schneller Pre-Filter; später optional durch OSRM-Distanzen ersetzbar.
"""
from __future__ import annotations

import math
from uuid import UUID

from app.schemas.external_event import (
    ExternalEventRead,
    NearbyShow,
    RadiusConflict,
)
from app.schemas.show import ShowRead
from app.schemas.venue import VenueRead

# Schwellenwert: Shows weiter als MAX_PROXIMITY_KM werden ignoriert
MAX_PROXIMITY_KM = 500.0

# Distanz-Bonus-Stufen (km → Punkte)
_DIST_BONUS_100 = 0.3
_DIST_BONUS_200 = 0.2
_DIST_BONUS_500 = 0.1  # Fallback bis MAX_PROXIMITY_KM

# Zeit-Bonus-Stufen (Tage → Punkte)
_TIME_BONUS_7 = 0.3
_TIME_BONUS_14 = 0.15


class ProximityService:
    """Berechnet Nähe zwischen External Events und eigenen Tour-Shows.

    Kann optional einen RoutingClient erhalten (für zukünftige OSRM-basierte
    Distanzberechnungen), nutzt aber standardmäßig die interne Haversine-Formel.
    """

    def __init__(self, routing_client: object | None = None) -> None:
        self._routing_client = routing_client

    # ------------------------------------------------------------------
    # Haversine-Distanz (Pure Math, kein API-Call)
    # ------------------------------------------------------------------

    @staticmethod
    def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Luftlinien-Distanz zwischen zwei Koordinaten in Kilometern.

        Verwendet die Haversine-Formel (Erdradius 6 371 km).
        Geeignet als schneller Pre-Filter vor teureren OSRM-Calls.
        """
        r = 6_371.0
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return 2.0 * r * math.asin(math.sqrt(a))

    # ------------------------------------------------------------------
    # Nähe-Score (0–1)
    # ------------------------------------------------------------------

    def calc_proximity_score(
        self,
        external_event: ExternalEventRead,
        own_shows: list[ShowRead],
        venues: dict[UUID, VenueRead],
    ) -> float:
        """Berechnet einen Proximity-Score zwischen 0 und 1.

        0.0 → kein eigener Show innerhalb 500 km
        1.0 → sehr nah (<100 km) und zeitlich optimal (±7 Tage)
        """
        if external_event.lat is None or external_event.lng is None:
            return 0.0

        best = 0.0

        for show in own_shows:
            if show.is_off_day or show.venue_id is None:
                continue
            venue = venues.get(show.venue_id)
            if venue is None or venue.lat is None or venue.lng is None:
                continue

            dist_km = self.haversine_distance(
                external_event.lat,
                external_event.lng,
                venue.lat,
                venue.lng,
            )
            if dist_km >= MAX_PROXIMITY_KM:
                continue

            dist_component = _dist_bonus(dist_km)
            time_component = _time_bonus(external_event, show)
            score = min(1.0, dist_component + time_component)
            if score > best:
                best = score

        return best

    # ------------------------------------------------------------------
    # Nächste Shows
    # ------------------------------------------------------------------

    def find_nearest_shows(
        self,
        external_event: ExternalEventRead,
        own_shows: list[ShowRead],
        venues: dict[UUID, VenueRead],
        max_count: int = 3,
        max_km: float = MAX_PROXIMITY_KM,
    ) -> list[NearbyShow]:
        """Gibt die bis zu `max_count` nächstgelegenen eigenen Shows zurück.

        Sortiert aufsteigend nach Luftlinien-Distanz, limitiert auf max_km.
        """
        if external_event.lat is None or external_event.lng is None:
            return []

        candidates: list[tuple[float, ShowRead, VenueRead]] = []

        for show in own_shows:
            if show.is_off_day or show.venue_id is None:
                continue
            venue = venues.get(show.venue_id)
            if venue is None or venue.lat is None or venue.lng is None:
                continue

            dist_km = self.haversine_distance(
                external_event.lat,
                external_event.lng,
                venue.lat,
                venue.lng,
            )
            if dist_km <= max_km:
                candidates.append((dist_km, show, venue))

        candidates.sort(key=lambda x: x[0])

        return [
            NearbyShow(
                show_id=show.id,
                venue_name=venue.name,
                city=venue.city,
                date=show.date,
                distance_km=round(dist_km, 2),
            )
            for dist_km, show, venue in candidates[:max_count]
        ]

    # ------------------------------------------------------------------
    # Radius-Konflikt-Check
    # ------------------------------------------------------------------

    def check_radius_conflicts(
        self,
        external_event: ExternalEventRead,
        own_shows: list[ShowRead],
        venues: dict[UUID, VenueRead],
    ) -> list[RadiusConflict]:
        """Gibt alle Radius-Klausel-Verletzungen zurück.

        Ein Konflikt liegt vor, wenn BEIDE Bedingungen erfüllt sind:
          1. Distanz(external_event, venue) ≤ clause_km
          2. Zeitdifferenz(external_event.date, show.date) ≤ clause_days_before/after

        Jede betroffene Venue wird maximal einmal zurückgegeben (strengster Konflikt).
        """
        if external_event.lat is None or external_event.lng is None:
            return []

        conflicts: list[RadiusConflict] = []
        seen_venue_ids: set[UUID] = set()

        for show in own_shows:
            if show.is_off_day or show.venue_id is None:
                continue
            venue = venues.get(show.venue_id)
            if venue is None or venue.lat is None or venue.lng is None:
                continue
            if venue.radius_clause_km is None:
                continue
            if venue.id in seen_venue_ids:
                continue

            dist_km = self.haversine_distance(
                external_event.lat,
                external_event.lng,
                venue.lat,
                venue.lng,
            )
            distance_ok = dist_km <= venue.radius_clause_km

            time_ok = _check_time_conflict(external_event, show, venue)

            if distance_ok and time_ok:
                seen_venue_ids.add(venue.id)
                conflicts.append(
                    RadiusConflict(
                        venue_id=venue.id,
                        venue_name=venue.name,
                        clause_km=venue.radius_clause_km,
                        clause_days_before=venue.radius_clause_days_before or 0,
                        clause_days_after=venue.radius_clause_days_after or 0,
                        conflict_type="both",
                    )
                )

        return conflicts


# ---------------------------------------------------------------------------
# Hilfsfunktionen (modul-intern)
# ---------------------------------------------------------------------------


def _dist_bonus(dist_km: float) -> float:
    if dist_km < 100:
        return _DIST_BONUS_100
    if dist_km < 200:
        return _DIST_BONUS_200
    return _DIST_BONUS_500


def _time_bonus(event: ExternalEventRead, show: ShowRead) -> float:
    if event.date is None or show.date is None:
        return 0.0
    day_diff = abs((show.date - event.date).days)
    if day_diff <= 7:
        return _TIME_BONUS_7
    if day_diff <= 14:
        return _TIME_BONUS_14
    return 0.0


def _check_time_conflict(
    event: ExternalEventRead,
    show: ShowRead,
    venue: VenueRead,
) -> bool:
    """True, wenn das Event im geschützten Zeitfenster der Venue liegt."""
    if event.date is None or show.date is None:
        return False

    day_diff = (show.date - event.date).days

    if day_diff > 0:
        # External Event ist VOR der Show → clause_days_before prüfen
        clause = venue.radius_clause_days_before
        return clause is not None and day_diff <= clause

    if day_diff < 0:
        # External Event ist NACH der Show → clause_days_after prüfen
        clause = venue.radius_clause_days_after
        return clause is not None and abs(day_diff) <= clause

    # Gleicher Tag → beide Klauseln greifen (wenn definiert)
    before_ok = venue.radius_clause_days_before is not None
    after_ok = venue.radius_clause_days_after is not None
    return before_ok or after_ok
