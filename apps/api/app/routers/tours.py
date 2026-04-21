"""Tours-Router — CRUD + Parameter-Tier-System.

Alle Endpoints sind durch JWT-Auth geschützt.
Flow: Route → TourService → TourRepository → Supabase.
"""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from supabase import Client

from app.auth.dependencies import get_current_user
from app.auth.schemas import UserContext
from app.dependencies import get_supabase_client
from app.repositories.tour_repository import TourRepository
from app.schemas.tour import (
    TourCreate,
    TourRead,
    TourStatus,
    TourSummaryPage,
    TourUpdate,
)
from app.schemas.tour_parameters import TourParameters
from app.services.tour_service import TourService

router = APIRouter(prefix="/tours", tags=["tours"])

# ------------------------------------------------------------------
# Dependency-Builder
# ------------------------------------------------------------------


def _get_service(
    client: Annotated[Client, Depends(get_supabase_client)],
) -> TourService:
    return TourService(TourRepository(client))  # type: ignore[arg-type]


_ServiceDep = Annotated[TourService, Depends(_get_service)]
_UserDep = Annotated[UserContext, Depends(get_current_user)]

# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------


@router.get("", response_model=TourSummaryPage, summary="Touren auflisten")
async def list_tours(
    svc: _ServiceDep,
    user: _UserDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    status: TourStatus | None = Query(default=None),
) -> TourSummaryPage:
    return await svc.list_tours(user.user_id, page, page_size, status)


@router.post(
    "",
    response_model=TourRead,
    status_code=status.HTTP_201_CREATED,
    summary="Tour anlegen",
)
async def create_tour(
    data: TourCreate,
    svc: _ServiceDep,
    user: _UserDep,
) -> TourRead:
    return await svc.create_tour(user.user_id, data)


@router.get("/{tour_id}", response_model=TourRead, summary="Tour abrufen")
async def get_tour(
    tour_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> TourRead:
    return await svc.get_tour(user.user_id, tour_id)


@router.patch("/{tour_id}", response_model=TourRead, summary="Tour aktualisieren")
async def update_tour(
    tour_id: UUID,
    data: TourUpdate,
    svc: _ServiceDep,
    user: _UserDep,
) -> TourRead:
    return await svc.update_tour(user.user_id, tour_id, data)


@router.delete(
    "/{tour_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Tour löschen (cascaded Shows)",
)
async def delete_tour(
    tour_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> None:
    await svc.delete_tour(user.user_id, tour_id)


# ------------------------------------------------------------------
# Parameter-Tier-System
# ------------------------------------------------------------------


class _ParametersResponse(TourRead):
    """TourRead erweitert um Warnings aus der Parameter-Validierung."""

    warnings: list[str] = []


@router.put(
    "/{tour_id}/parameters",
    response_model=_ParametersResponse,
    summary="Solver-Parameter speichern",
    description=(
        "Speichert TourParameters als JSONB. Gibt optionale Warnings zurück "
        "(z. B. Startdatum in der Vergangenheit). Harte Validierungsfehler → 422."
    ),
)
async def update_parameters(
    tour_id: UUID,
    params: TourParameters,
    svc: _ServiceDep,
    user: _UserDep,
) -> _ParametersResponse:
    tour = await svc.get_tour(user.user_id, tour_id)
    warnings = svc.validate_parameters(params, tour)
    updated = await svc.update_parameters(user.user_id, tour_id, params)
    return _ParametersResponse(**updated.model_dump(), warnings=warnings)


@router.get(
    "/{tour_id}/summary",
    summary="Aggregierte Tour-Infos",
)
async def get_tour_summary(
    tour_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> dict:  # type: ignore[type-arg]
    return await svc.get_tour_summary(user.user_id, tour_id)
