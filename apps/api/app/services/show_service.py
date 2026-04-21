"""ShowService — Business-Logic für Show-CRUD, Radius-Checks und Datum-Konflikte.

Schicht zwischen Routes und ShowRepository/VenueRepository.
Radius-Klausel: 4D-Constraint (lat, lng, date_from, date_to).
"""
from __future__ import annotations

from datetime import date, timedelta
from math import asin, cos, radians, sin, sqrt
from uuid import UUID

from fastapi import HTTPException, status

from app.repositories.show_repository import ShowRepository
from app.schemas.alert import AlertRead, AlertSeverity, AlertStatus, AlertType
from app.schemas.common import Pagination
from app.schemas.show import ShowCreate, ShowPage, ShowRead, ShowStatus, ShowUpdate

# Sentinel für fehlende Alert-UUID (Radius-Alerts sind transient — kein DB-Write hier)
_NO_UUID = "00000000-0000-0000-0000-000000000000"


class ShowService:
    def __init__(self, repo: ShowRepository) -> None:
        self._repo = repo

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    async def list_shows(
        self,
        user_id: UUID,
        tour_id: UUID | None = None,
        venue_id: UUID | None = None,
        show_status: ShowStatus | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> ShowPage:
        items, total = await self._repo.list_shows(
            user_id, tour_id, venue_id, show_status, page, page_size
        )
        return ShowPage(
            items=items,
            pagination=Pagination(page=page, page_size=page_size, total=total),
        )

    async def get_show(self, user_id: UUID, show_id: UUID) -> ShowRead:
        show = await self._repo.get_by_id(user_id, show_id)
        if show is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Show {show_id} nicht gefunden.",
            )
        return show

    async def get_shows_for_tour(
        self, user_id: UUID, tour_id: UUID
    ) -> list[ShowRead]:
        return await self._repo.get_by_tour(user_id, tour_id)

    async def create_show(
        self, user_id: UUID, data: ShowCreate
    ) -> tuple[ShowRead, list[AlertRead]]:
        """Erstellt Show und gibt mögliche Radius-Konflikte zurück.

        Returns:
            (ShowRead, list[AlertRead]) — leere Alert-Liste = kein Konflikt.
        """
        # Datum-Konflikt-Prüfung (gleiches Datum, gleiche Tour)
        if await self._repo.is_date_occupied(user_id, data.tour_id, data.date):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"In der Tour ist am {data.date} bereits eine Show oder ein "
                    "Off-Day eingetragen."
                ),
            )

        show = await self._repo.create(user_id, data)

        # Radius-Check nur wenn Venue angegeben
        alerts: list[AlertRead] = []
        if data.venue_id is not None:
            alerts = await self.check_radius_conflicts(user_id, data)

        return show, alerts

    async def update_show(
        self, user_id: UUID, show_id: UUID, data: ShowUpdate
    ) -> ShowRead:
        # Existenz-Check
        existing = await self.get_show(user_id, show_id)

        # Datum-Konflikt-Check (nur wenn Datum geändert wird)
        new_date = data.date or existing.date
        if data.date and data.date != existing.date:
            if await self._repo.is_date_occupied(
                user_id, existing.tour_id, new_date, exclude_show_id=show_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"In der Tour ist am {new_date} bereits eine Show oder ein "
                        "Off-Day eingetragen."
                    ),
                )

        updated = await self._repo.update(user_id, show_id, data)
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Show {show_id} nicht gefunden.",
            )
        return updated

    async def delete_show(self, user_id: UUID, show_id: UUID) -> None:
        await self.get_show(user_id, show_id)  # 404 wenn nicht vorhanden
        deleted = await self._repo.delete(user_id, show_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Show konnte nicht gelöscht werden.",
            )

    # ------------------------------------------------------------------
    # Radius-Klausel-Check
    # ------------------------------------------------------------------

    async def check_radius_conflicts(
        self, user_id: UUID, show: ShowCreate
    ) -> list[AlertRead]:
        """Prüft Radius-Klauseln der Venue gegen andere Shows der aktiven Tour.

        Holt Venue-Daten aus der DB und vergleicht geo-zeitlich mit allen
        anderen Shows der Tour im Klausel-Zeitfenster.

        Hinweis: Diese Methode macht DB-Calls über Supabase direkt über
        das ShowRepository (welches den AsyncClient hält). Um die Venue-Daten
        zu lesen, greift sie auf den Raw-Client zu. In Wave 2b wird ein
        VenueRepository ergänzt — dann wird hier injiziert.
        """
        if show.venue_id is None:
            return []

        # Venue-Daten laden (direkt über shared Client im Repo)
        venue_resp = await (
            self._repo._db.table("venues")
            .select(
                "id, city, lat, lng, radius_clause_km, "
                "radius_clause_days_before, radius_clause_days_after"
            )
            .eq("id", str(show.venue_id))
            .eq("user_id", str(user_id))
            .single()
            .execute()
        )
        if not venue_resp.data:
            return []

        venue = venue_resp.data
        radius_km: int | None = venue.get("radius_clause_km")
        days_before: int | None = venue.get("radius_clause_days_before")
        days_after: int | None = venue.get("radius_clause_days_after")

        if not radius_km or (not days_before and not days_after):
            return []

        date_from = show.date - timedelta(days=days_before or 0)
        date_to = show.date + timedelta(days=days_after or 0)

        nearby_shows = await self._repo.find_shows_near_venue(
            user_id, show.tour_id, show.venue_id, date_from, date_to
        )
        if not nearby_shows:
            return []

        # Für jede nahe Show: Venue laden und Distanz berechnen
        alerts: list[AlertRead] = []
        for nearby in nearby_shows:
            if nearby.venue_id is None:
                continue
            other_venue_resp = await (
                self._repo._db.table("venues")
                .select("id, city, lat, lng")
                .eq("id", str(nearby.venue_id))
                .single()
                .execute()
            )
            if not other_venue_resp.data:
                continue
            other_venue = other_venue_resp.data
            if other_venue.get("lat") is None or venue.get("lat") is None:
                continue

            dist_km = _haversine(
                venue["lat"], venue["lng"],
                other_venue["lat"], other_venue["lng"],
            )
            if dist_km <= radius_km:
                alerts.append(
                    AlertRead(
                        id=_NO_UUID,  # type: ignore[arg-type]
                        tour_id=show.tour_id,
                        type=AlertType.RADIUS_CONFLICT,
                        severity=AlertSeverity.WARNING,
                        message=(
                            f"Radius-Konflikt: Show in {venue['city']} am {show.date} "
                            f"verstößt gegen {radius_km}-km-Klausel. "
                            f"Andere Show: {other_venue['city']} am {nearby.date} "
                            f"({dist_km:.0f} km entfernt)."
                        ),
                        related_entity_type="show",
                        related_entity_id=nearby.id,
                        proposed_solutions=[
                            {
                                "description": (
                                    f"Verschiebe Show in {other_venue['city']} "
                                    f"außerhalb des Sperrzeitraums "
                                    f"({date_from} – {date_to})."
                                ),
                                "impact": f"Entfernung: {dist_km:.0f} km",
                            }
                        ],
                        status=AlertStatus.OPEN,
                        created_at=show.date,  # type: ignore[arg-type]
                    )
                )
        return alerts

    # ------------------------------------------------------------------
    # Datum-Konflikt-Prüfung (standalone)
    # ------------------------------------------------------------------

    async def validate_date_conflict(
        self, user_id: UUID, show: ShowCreate
    ) -> bool:
        """True wenn Datum bereits belegt, False wenn frei."""
        return await self._repo.is_date_occupied(user_id, show.tour_id, show.date)


# ------------------------------------------------------------------
# Haversine-Distanz-Berechnung (km)
# ------------------------------------------------------------------

def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine-Formel: Luftlinien-Distanz zwischen zwei Geo-Punkten in km."""
    R = 6371.0
    phi1, phi2 = radians(lat1), radians(lat2)
    dphi = radians(lat2 - lat1)
    dlam = radians(lon2 - lon1)
    a = sin(dphi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(dlam / 2) ** 2
    return 2 * R * asin(sqrt(a))
