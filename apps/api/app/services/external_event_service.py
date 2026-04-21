"""ExternalEventService — Business-Logic für External Events.

Orchestriert Repository-Zugriffe und ProximityService.
Enthält keine direkten DB-Calls.
"""
from __future__ import annotations

from datetime import date
from uuid import UUID

from fastapi import HTTPException, status

from app.repositories.external_event_repository import ExternalEventRepository
from app.repositories.show_repository import ShowRepository
from app.repositories.venue_repository import VenueRepository
from app.schemas.common import Pagination
from app.schemas.external_event import (
    ExternalEventCreate,
    ExternalEventPage,
    ExternalEventRead,
    ExternalEventType,
    ExternalEventUpdate,
    ExternalEventWithProximity,
)
from app.services.proximity_service import ProximityService


class ExternalEventService:
    def __init__(
        self,
        event_repo: ExternalEventRepository,
        show_repo: ShowRepository,
        venue_repo: VenueRepository,
        proximity_svc: ProximityService,
    ) -> None:
        self._event_repo = event_repo
        self._show_repo = show_repo
        self._venue_repo = venue_repo
        self._proximity = proximity_svc

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    async def list_events(
        self,
        user_id: UUID,
        type: ExternalEventType | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> ExternalEventPage:
        items, total = await self._event_repo.list_events(
            user_id,
            type=type,
            date_from=date_from,
            date_to=date_to,
            page=page,
            page_size=page_size,
        )
        return ExternalEventPage(
            items=items,
            pagination=Pagination(page=page, page_size=page_size, total=total),
        )

    async def get_event(self, user_id: UUID, event_id: UUID) -> ExternalEventRead:
        event = await self._event_repo.get_by_id(user_id, event_id)
        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"External Event {event_id} nicht gefunden.",
            )
        return event

    async def create_event(
        self, user_id: UUID, data: ExternalEventCreate
    ) -> ExternalEventRead:
        return await self._event_repo.create(user_id, data)

    async def update_event(
        self, user_id: UUID, event_id: UUID, data: ExternalEventUpdate
    ) -> ExternalEventRead:
        updated = await self._event_repo.update(user_id, event_id, data)
        if updated is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"External Event {event_id} nicht gefunden.",
            )
        return updated

    async def delete_event(self, user_id: UUID, event_id: UUID) -> None:
        deleted = await self._event_repo.delete(user_id, event_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"External Event {event_id} nicht gefunden.",
            )

    # ------------------------------------------------------------------
    # Proximity-Analyse
    # ------------------------------------------------------------------

    async def evaluate_event(
        self,
        user_id: UUID,
        event_id: UUID,
        tour_id: UUID | None = None,
    ) -> ExternalEventWithProximity:
        """Lädt das Event, berechnet Proximity-Score und Radius-Konflikte.

        Wenn tour_id angegeben → nur Shows dieser Tour.
        Sonst → alle Shows des Users (page_size 200, erste Seite).
        """
        event = await self._event_repo.get_by_id(user_id, event_id)
        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"External Event {event_id} nicht gefunden.",
            )

        if tour_id is not None:
            own_shows = await self._show_repo.get_by_tour(user_id, tour_id)
        else:
            own_shows, _ = await self._show_repo.list_shows(
                user_id, page=1, page_size=200
            )

        venue_ids = [s.venue_id for s in own_shows if s.venue_id is not None]
        venues_list = await self._venue_repo.get_by_ids(user_id, venue_ids)
        venues = {v.id: v for v in venues_list}

        nearest = self._proximity.find_nearest_shows(event, own_shows, venues)
        conflicts = self._proximity.check_radius_conflicts(event, own_shows, venues)
        score = self._proximity.calc_proximity_score(event, own_shows, venues)

        return ExternalEventWithProximity(
            **event.model_dump(),
            nearest_own_shows=nearest,
            radius_conflicts=conflicts,
            proximity_score=score,
        )
