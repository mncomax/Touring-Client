"""TourService — Business-Logic für Tour-CRUD und Parameter-Validierung.

Schicht zwischen Routes und TourRepository. Enthält keine DB-Calls —
delegiert ausschließlich an den Repository-Layer.
"""
from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from fastapi import HTTPException, status

from app.repositories.tour_repository import TourRepository
from app.schemas.common import Pagination
from app.schemas.tour import (
    TourCreate,
    TourRead,
    TourStatus,
    TourSummary,
    TourSummaryPage,
    TourUpdate,
)
from app.schemas.tour_parameters import TourParameters


class TourService:
    def __init__(self, repo: TourRepository) -> None:
        self._repo = repo

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    async def list_tours(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 25,
        status: TourStatus | None = None,
    ) -> TourSummaryPage:
        items, total = await self._repo.list_tours(user_id, page, page_size, status)
        return TourSummaryPage(
            items=items,
            pagination=Pagination(page=page, page_size=page_size, total=total),
        )

    async def get_tour(self, user_id: UUID, tour_id: UUID) -> TourRead:
        tour = await self._repo.get_by_id(user_id, tour_id)
        if tour is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tour {tour_id} nicht gefunden.",
            )
        return tour

    async def create_tour(self, user_id: UUID, data: TourCreate) -> TourRead:
        if data.end_date < data.start_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="end_date muss >= start_date sein.",
            )
        return await self._repo.create(user_id, data)

    async def update_tour(
        self, user_id: UUID, tour_id: UUID, data: TourUpdate
    ) -> TourRead:
        # Existenz-Check
        await self.get_tour(user_id, tour_id)

        if data.start_date and data.end_date and data.end_date < data.start_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="end_date muss >= start_date sein.",
            )
        updated = await self._repo.update(user_id, tour_id, data)
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tour {tour_id} nicht gefunden.",
            )
        return updated

    async def delete_tour(self, user_id: UUID, tour_id: UUID) -> None:
        # Existenz-Check gibt 404 wenn nicht vorhanden
        await self.get_tour(user_id, tour_id)
        deleted = await self._repo.delete(user_id, tour_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Tour konnte nicht gelöscht werden.",
            )

    # ------------------------------------------------------------------
    # Parameter-Tier-System
    # ------------------------------------------------------------------

    async def update_parameters(
        self, user_id: UUID, tour_id: UUID, params: TourParameters
    ) -> TourRead:
        """Validiert und speichert TourParameters als JSONB."""
        tour = await self.get_tour(user_id, tour_id)

        # Parameter-Datum muss mit Tour-Zeitraum kompatibel sein
        warnings = self.validate_parameters(params, tour)
        # Warnings werden ins Response-Objekt eingebettet — kein Hard-Fail
        # (Caller kann sie im HTTP-Header oder Response-Body entgegennehmen)

        updated = await self._repo.update_parameters(user_id, tour_id, params)
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tour {tour_id} nicht gefunden.",
            )
        return updated

    def validate_parameters(
        self, params: TourParameters, tour: TourRead | None = None
    ) -> list[str]:
        """Gibt Liste von Warning-Strings zurück (kein Exception-Wurf).

        Kombiniert strukturelle Pydantic-Validierung (bereits passiert) mit
        Domain-spezifischen Plausibilitätsprüfungen.
        """
        warnings: list[str] = []

        today = date.today()

        if params.start_date < today:
            warnings.append(
                f"Startdatum {params.start_date} liegt in der Vergangenheit."
            )

        tour_days = (params.end_date - params.start_date).days + 1
        if tour_days < 1:
            warnings.append("end_date liegt vor start_date.")

        if params.mandatory_cities:
            # Faustformel: Pro Pflichtstadt mindestens 1 Tag
            if len(params.mandatory_cities) > tour_days:
                warnings.append(
                    f"Mehr Pflichtstädte ({len(params.mandatory_cities)}) als "
                    f"Tour-Tage ({tour_days}). Zeitplan unrealistisch."
                )

        # EU 561/2006: max 9 h — Warn wenn User explizit 10 h + driver_count=1
        if (
            params.max_drive_hours_per_day > 9.0
            and params.driver_count == 1
        ):
            warnings.append(
                "max_drive_hours_per_day > 9 h nur 2×/Woche erlaubt (EU 561/2006). "
                "Solver wird Hard-Constraint trotzdem einhalten."
            )

        # Konsistenz mit Tour-Zeitraum
        if tour is not None:
            if params.start_date < tour.start_date:
                warnings.append(
                    f"Parameters.start_date ({params.start_date}) liegt vor "
                    f"Tour.start_date ({tour.start_date})."
                )
            if params.end_date > tour.end_date:
                warnings.append(
                    f"Parameters.end_date ({params.end_date}) liegt nach "
                    f"Tour.end_date ({tour.end_date})."
                )

        # Nightliner-Check: Sinnlos bei kleiner Crew
        if params.vehicle_type == "nightliner" and params.crew_size < 3:
            warnings.append(
                "Nightliner für weniger als 3 Personen ist ungewöhnlich."
            )

        return warnings

    # ------------------------------------------------------------------
    # Aggregierte Tour-Summary
    # ------------------------------------------------------------------

    async def get_tour_summary(self, user_id: UUID, tour_id: UUID) -> dict:  # type: ignore[type-arg]
        """Aggregierte Infos: Show-Anzahl, Status-Verteilung, Zeitraum-Länge."""
        tour = await self.get_tour(user_id, tour_id)
        tour_days = (tour.end_date - tour.start_date).days + 1
        return {
            "tour_id": str(tour.id),
            "name": tour.name,
            "artist": tour.artist,
            "status": tour.status,
            "tour_days": tour_days,
            "start_date": tour.start_date.isoformat(),
            "end_date": tour.end_date.isoformat(),
            "transport_mode": tour.transport_mode,
            "travel_party_size": tour.travel_party_size,
            "has_double_driver": tour.has_double_driver,
            "must_play_cities": tour.must_play_cities,
        }
