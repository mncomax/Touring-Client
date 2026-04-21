"""Shows-Router — CRUD inkl. Radius-Konflikt-Check und Datum-Validierung.

Alle Endpoints sind durch JWT-Auth geschützt.
Flow: Route → ShowService → ShowRepository → Supabase.
"""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from supabase import Client

from app.auth.dependencies import get_current_user
from app.auth.schemas import UserContext
from app.dependencies import get_supabase_client
from app.repositories.show_repository import ShowRepository
from app.schemas.alert import AlertRead
from app.schemas.show import ShowCreate, ShowPage, ShowRead, ShowStatus, ShowUpdate
from app.services.show_service import ShowService

router = APIRouter(prefix="/shows", tags=["shows"])

# ------------------------------------------------------------------
# Dependency-Builder
# ------------------------------------------------------------------


def _get_service(
    client: Annotated[Client, Depends(get_supabase_client)],
) -> ShowService:
    return ShowService(ShowRepository(client))  # type: ignore[arg-type]


_ServiceDep = Annotated[ShowService, Depends(_get_service)]
_UserDep = Annotated[UserContext, Depends(get_current_user)]

# ------------------------------------------------------------------
# Paginierte Show-Liste (global oder gefiltert)
# ------------------------------------------------------------------


@router.get("", response_model=ShowPage, summary="Shows auflisten")
async def list_shows(
    svc: _ServiceDep,
    user: _UserDep,
    tour_id: UUID | None = Query(default=None),
    venue_id: UUID | None = Query(default=None),
    show_status: ShowStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> ShowPage:
    return await svc.list_shows(
        user.user_id, tour_id, venue_id, show_status, page, page_size
    )


# ------------------------------------------------------------------
# Show erstellen (inkl. Radius-Check-Response)
# ------------------------------------------------------------------


class _ShowCreateResponse(ShowRead):
    """ShowRead + transiente Radius-Konflikt-Alerts."""

    alerts: list[AlertRead] = []


@router.post(
    "",
    response_model=_ShowCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Show anlegen",
    description=(
        "Legt eine neue Show an. Gibt mögliche Radius-Konflikte als `alerts` "
        "zurück — Show wird trotzdem gespeichert (non-blocking)."
    ),
)
async def create_show(
    data: ShowCreate,
    svc: _ServiceDep,
    user: _UserDep,
) -> _ShowCreateResponse:
    show, alerts = await svc.create_show(user.user_id, data)
    return _ShowCreateResponse(**show.model_dump(), alerts=alerts)


# ------------------------------------------------------------------
# Show abrufen / aktualisieren / löschen
# ------------------------------------------------------------------


@router.get("/{show_id}", response_model=ShowRead, summary="Show abrufen")
async def get_show(
    show_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> ShowRead:
    return await svc.get_show(user.user_id, show_id)


@router.patch("/{show_id}", response_model=ShowRead, summary="Show aktualisieren")
async def update_show(
    show_id: UUID,
    data: ShowUpdate,
    svc: _ServiceDep,
    user: _UserDep,
) -> ShowRead:
    return await svc.update_show(user.user_id, show_id, data)


@router.delete(
    "/{show_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Show löschen",
)
async def delete_show(
    show_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> None:
    await svc.delete_show(user.user_id, show_id)


# ------------------------------------------------------------------
# Alle Shows einer Tour
# ------------------------------------------------------------------


@router.get(
    "/by-tour/{tour_id}",
    response_model=list[ShowRead],
    summary="Alle Shows einer Tour abrufen",
)
async def get_shows_for_tour(
    tour_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> list[ShowRead]:
    return await svc.get_shows_for_tour(user.user_id, tour_id)
