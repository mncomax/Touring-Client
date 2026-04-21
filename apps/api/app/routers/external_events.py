"""External-Events-Router.

Endpoints:
  GET    /external-events
  POST   /external-events
  GET    /external-events/{id}
  PATCH  /external-events/{id}
  DELETE /external-events/{id}
  GET    /external-events/{id}/evaluate
"""
from __future__ import annotations

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from supabase import Client

from app.auth.dependencies import get_current_user
from app.auth.schemas import UserContext
from app.dependencies import get_supabase_client
from app.repositories.external_event_repository import ExternalEventRepository
from app.repositories.show_repository import ShowRepository
from app.repositories.venue_repository import VenueRepository
from app.schemas.external_event import (
    ExternalEventCreate,
    ExternalEventPage,
    ExternalEventRead,
    ExternalEventType,
    ExternalEventUpdate,
    ExternalEventWithProximity,
)
from app.services.external_event_service import ExternalEventService
from app.services.proximity_service import ProximityService

router = APIRouter(prefix="/external-events", tags=["external-events"])


# ---------------------------------------------------------------------------
# Dependency
# ---------------------------------------------------------------------------


def _get_service(db: Client = Depends(get_supabase_client)) -> ExternalEventService:
    return ExternalEventService(
        event_repo=ExternalEventRepository(db),  # type: ignore[arg-type]
        show_repo=ShowRepository(db),  # type: ignore[arg-type]
        venue_repo=VenueRepository(db),  # type: ignore[arg-type]
        proximity_svc=ProximityService(),
    )


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------


@router.get("", response_model=ExternalEventPage)
async def list_external_events(
    type: ExternalEventType | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    current_user: UserContext = Depends(get_current_user),
    svc: ExternalEventService = Depends(_get_service),
) -> ExternalEventPage:
    return await svc.list_events(
        current_user.user_id,
        type=type,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ExternalEventRead, status_code=status.HTTP_201_CREATED)
async def create_external_event(
    body: ExternalEventCreate,
    current_user: UserContext = Depends(get_current_user),
    svc: ExternalEventService = Depends(_get_service),
) -> ExternalEventRead:
    return await svc.create_event(current_user.user_id, body)


@router.get("/{event_id}", response_model=ExternalEventRead)
async def get_external_event(
    event_id: UUID,
    current_user: UserContext = Depends(get_current_user),
    svc: ExternalEventService = Depends(_get_service),
) -> ExternalEventRead:
    return await svc.get_event(current_user.user_id, event_id)


@router.patch("/{event_id}", response_model=ExternalEventRead)
async def update_external_event(
    event_id: UUID,
    body: ExternalEventUpdate,
    current_user: UserContext = Depends(get_current_user),
    svc: ExternalEventService = Depends(_get_service),
) -> ExternalEventRead:
    return await svc.update_event(current_user.user_id, event_id, body)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_external_event(
    event_id: UUID,
    current_user: UserContext = Depends(get_current_user),
    svc: ExternalEventService = Depends(_get_service),
) -> None:
    await svc.delete_event(current_user.user_id, event_id)


# ---------------------------------------------------------------------------
# Evaluate (Proximity + Radius-Konflikt)
# ---------------------------------------------------------------------------


@router.get("/{event_id}/evaluate", response_model=ExternalEventWithProximity)
async def evaluate_external_event(
    event_id: UUID,
    tour_id: UUID | None = Query(default=None, description="Tour-ID für Show-Filterung"),
    current_user: UserContext = Depends(get_current_user),
    svc: ExternalEventService = Depends(_get_service),
) -> ExternalEventWithProximity:
    """Berechnet Proximity-Score und Radius-Konflikte für ein External Event.

    Vergleicht das Event mit allen Shows der angegebenen Tour (oder allen
    aktiven Shows, wenn keine tour_id übergeben wird).
    """
    return await svc.evaluate_event(current_user.user_id, event_id, tour_id=tour_id)
