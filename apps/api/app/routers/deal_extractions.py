"""API-Router für Deal-Extractions (Human-in-the-Loop).

Endpunkte:
  GET  /deal-extractions               — Liste (gefiltert nach document_id, status)
  GET  /deal-extractions/{id}          — Detail
  POST /deal-extractions/{id}/approve  — Bestätigt & schreibt Venue-Felder
  POST /deal-extractions/{id}/reject   — Verwirft Extraction
"""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.repositories.deal_extraction_repository import DealExtractionRepository
from app.repositories.venue_repository import VenueRepository
from app.schemas.deal_extraction import (
    DealExtractionPage,
    DealExtractionRead,
    DealExtractionReject,
    DealExtractionStatus,
)
from app.schemas.common import Pagination
from app.schemas.venue import VenueRead
from app.services.extraction_service import (
    ExtractionAlreadyProcessedError,
    ExtractionService,
)
from app.services.llm.gateway import LlmGateway
from app.services.llm.persistence import SupabaseLike

router = APIRouter(prefix="/deal-extractions", tags=["deal-extractions"])


# ------------------------------------------------------------------
# Dependency-Factories
# ------------------------------------------------------------------
# Echte Dependency-Injection via FastAPI würde einen zentralen
# `get_supabase_client()`-Dep benötigen — hier als Stub vorbereitet.
# In Wave 3 wird dieser durch den echten Supabase-Client ersetzt.


def _get_extraction_service() -> ExtractionService:  # pragma: no cover
    """Stub-Factory — wird in Tests per `app.dependency_overrides` ersetzt."""
    raise NotImplementedError(
        "ExtractionService-Dependency muss per dependency_overrides injiziert werden."
    )


ExtractionServiceDep = Annotated[ExtractionService, Depends(_get_extraction_service)]


def _get_user_id() -> UUID:  # pragma: no cover
    """Stub: liefert User-ID aus JWT (Wave 3: echte Auth-Middleware)."""
    raise NotImplementedError(
        "Auth-Middleware noch nicht implementiert — User-ID fehlt."
    )


UserIdDep = Annotated[UUID, Depends(_get_user_id)]


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------


@router.get("", response_model=DealExtractionPage)
async def list_deal_extractions(
    service: ExtractionServiceDep,
    user_id: UserIdDep,
    document_id: Annotated[UUID | None, Query()] = None,
    extraction_status: Annotated[DealExtractionStatus | None, Query(alias="status")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> DealExtractionPage:
    """Gibt alle Extractions des aktuellen Users zurück (paginiert)."""
    items = await service._extraction_repo.list_extractions(
        user_id=user_id,
        document_id=document_id,
        status=extraction_status,
        page=page,
        page_size=page_size,
    )
    return DealExtractionPage(
        items=items,
        pagination=Pagination(page=page, page_size=page_size, total=len(items)),
    )


@router.get("/{extraction_id}", response_model=DealExtractionRead)
async def get_deal_extraction(
    extraction_id: UUID,
    service: ExtractionServiceDep,
    user_id: UserIdDep,
) -> DealExtractionRead:
    """Gibt eine einzelne Extraction zurück."""
    extraction = await service._extraction_repo.get_by_id(user_id, extraction_id)
    if extraction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Extraction {extraction_id} nicht gefunden.",
        )
    return extraction


@router.post(
    "/{extraction_id}/approve",
    response_model=VenueRead,
    status_code=status.HTTP_200_OK,
)
async def approve_deal_extraction(
    extraction_id: UUID,
    service: ExtractionServiceDep,
    user_id: UserIdDep,
) -> VenueRead:
    """Bestätigt eine Extraction und schreibt die Felder in das Venue.

    Gibt das (aktualisierte oder neu erstellte) VenueRead zurück.
    """
    try:
        return await service.approve_extraction(
            user_id=user_id,
            extraction_id=extraction_id,
        )
    except ExtractionAlreadyProcessedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/{extraction_id}/reject",
    response_model=DealExtractionRead,
    status_code=status.HTTP_200_OK,
)
async def reject_deal_extraction(
    extraction_id: UUID,
    body: DealExtractionReject,
    service: ExtractionServiceDep,
    user_id: UserIdDep,
) -> DealExtractionRead:
    """Verwirft eine Extraction (kein Venue-Write)."""
    try:
        return await service.reject_extraction(
            user_id=user_id,
            extraction_id=extraction_id,
            reason=body.reason,
        )
    except ExtractionAlreadyProcessedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
