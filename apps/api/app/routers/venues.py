"""Venue-Router — alle /venues-Endpoints gemäß OpenAPI-Spec."""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from supabase import Client

from app.auth.dependencies import get_current_user
from app.auth.schemas import UserContext
from app.dependencies import get_geocoder, get_supabase_client
from app.repositories.venue_repository import VenueRepository
from app.schemas.venue import (
    VenueCreate,
    VenueImportResult,
    VenuePage,
    VenueRead,
    VenueUpdate,
)
from app.services.routing.geocoder import Geocoder
from app.services.venue_service import VenueService

router = APIRouter(prefix="/venues", tags=["venues"])

# ------------------------------------------------------------------
# Dependency-Builder
# ------------------------------------------------------------------


def _build_service(
    client: Annotated[Client, Depends(get_supabase_client)],
    geocoder: Annotated[Geocoder, Depends(get_geocoder)],
) -> VenueService:
    return VenueService(VenueRepository(client, geocoder))


_ServiceDep = Annotated[VenueService, Depends(_build_service)]
_UserDep = Annotated[UserContext, Depends(get_current_user)]

# ------------------------------------------------------------------
# Collection
# ------------------------------------------------------------------


@router.get("", response_model=VenuePage, summary="Venues auflisten")
async def list_venues(
    svc: _ServiceDep,
    user: _UserDep,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    city: str | None = Query(default=None),
    country: str | None = Query(default=None),
    search: str | None = Query(default=None, description="Suche im Venue-Namen (ILIKE)"),
) -> VenuePage:
    return await svc.list_venues(
        user.user_id,
        page=page,
        page_size=page_size,
        city=city,
        country=country,
        search=search,
    )


@router.post(
    "",
    response_model=VenueRead,
    status_code=status.HTTP_201_CREATED,
    summary="Venue anlegen",
)
async def create_venue(
    data: VenueCreate,
    svc: _ServiceDep,
    user: _UserDep,
) -> VenueRead:
    return await svc.create_venue(user.user_id, data)


# ------------------------------------------------------------------
# Import (vor /{venue_id}, damit /venues/import nicht als venue_id erkannt wird)
# ------------------------------------------------------------------


@router.post(
    "/import",
    response_model=VenueImportResult,
    status_code=status.HTTP_200_OK,
    summary="Venues aus CSV oder XLSX importieren",
)
async def import_venues(
    file: UploadFile,
    svc: _ServiceDep,
    user: _UserDep,
    dry_run: bool = Query(default=False, description="Nur validieren, nicht schreiben"),
) -> VenueImportResult:
    content = await file.read()
    mime_type = file.content_type or "text/csv"
    return await svc.import_venues(user.user_id, content, mime_type, dry_run=dry_run)


# ------------------------------------------------------------------
# Single Resource
# ------------------------------------------------------------------


@router.get("/{venue_id}", response_model=VenueRead, summary="Einzelnes Venue abrufen")
async def get_venue(
    venue_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> VenueRead:
    venue = await svc.get_venue(user.user_id, venue_id)
    if venue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Venue nicht gefunden")
    return venue


@router.patch(
    "/{venue_id}",
    response_model=VenueRead,
    summary="Venue aktualisieren (partial)",
)
async def update_venue(
    venue_id: UUID,
    data: VenueUpdate,
    svc: _ServiceDep,
    user: _UserDep,
) -> VenueRead:
    venue = await svc.update_venue(user.user_id, venue_id, data)
    if venue is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Venue nicht gefunden")
    return venue


@router.delete(
    "/{venue_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Venue löschen",
)
async def delete_venue(
    venue_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> None:
    deleted = await svc.delete_venue(user.user_id, venue_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Venue nicht gefunden")
