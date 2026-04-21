"""Jobs-Router — Endpoints für asynchrone Hintergrund-Jobs.

POST /jobs/solver/{tour_id}  → Solver-Job starten (202 Accepted)
GET  /jobs/{id}              → Job-Status abfragen (Polling)
DELETE /jobs/{id}            → Job abbrechen

Authentifizierung: Supabase-JWT via Authorization-Header (gleiche Dependency wie tours.py).
"""
from __future__ import annotations

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client

from app.auth.dependencies import get_current_user
from app.auth.schemas import UserContext
from app.dependencies import get_supabase_client
from app.repositories.job_repository import JobRepository
from app.repositories.tour_repository import TourRepository
from app.schemas.job import JobAccepted, JobAcceptedStatus, JobRead, JobStatus, JobType, SolverRunRequest
from app.schemas.tour_parameters import TourParameters
from app.services.job_service import JobService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])


# ------------------------------------------------------------------
# Dependency-Builder
# ------------------------------------------------------------------


def _get_job_service(
    client: Annotated[Client, Depends(get_supabase_client)],
) -> JobService:
    return JobService(client)  # type: ignore[arg-type]


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------


@router.post(
    "/solver/{tour_id}",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=JobAccepted,
    summary="Solver-Job starten",
    description=(
        "Startet einen asynchronen Route-Solver-Job für die angegebene Tour. "
        "Gibt sofort 202 Accepted mit der Job-ID zurück. "
        "Status via GET /jobs/{id} pollen."
    ),
)
async def submit_solver_job(
    tour_id: UUID,
    body: SolverRunRequest,
    user: Annotated[UserContext, Depends(get_current_user)],
    client: Annotated[Client, Depends(get_supabase_client)],
) -> JobAccepted:
    tour_repo = TourRepository(client)  # type: ignore[arg-type]
    tour = await tour_repo.get_by_id(user.user_id, tour_id)
    if tour is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tour nicht gefunden.",
        )

    # TourParameters aus Tour-Objekt lesen oder Defaults verwenden
    params: TourParameters = _resolve_parameters(tour, body)

    svc = JobService(client)  # type: ignore[arg-type]
    job = await svc.submit_solver_job(
        user_id=user.user_id,
        tour_id=tour_id,
        config=params,
    )
    return JobAccepted(job_id=job.id, status=JobAcceptedStatus.PENDING)


@router.get(
    "/{job_id}",
    response_model=JobRead,
    summary="Job-Status abfragen",
    description="Gibt aktuellen Status, Fortschritt und ggf. Ergebnis eines Jobs zurück.",
)
async def get_job(
    job_id: UUID,
    user: Annotated[UserContext, Depends(get_current_user)],
    svc: Annotated[JobService, Depends(_get_job_service)],
) -> JobRead:
    return await svc.get_job_status(user.user_id, job_id)


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Job abbrechen",
    description=(
        "Widerruft einen laufenden Job (terminate=True an Celery-Worker). "
        "Bereits abgeschlossene Jobs → 409 Conflict."
    ),
)
async def cancel_job(
    job_id: UUID,
    user: Annotated[UserContext, Depends(get_current_user)],
    svc: Annotated[JobService, Depends(_get_job_service)],
) -> None:
    await svc.cancel_job(user.user_id, job_id)


# ------------------------------------------------------------------
# Helper
# ------------------------------------------------------------------


def _resolve_parameters(tour: object, body: SolverRunRequest) -> TourParameters:
    """Liest TourParameters aus dem Tour-Objekt und überschreibt ggf. Weights.

    Falls die Tour noch keine Parameter hat, werden Defaults aus Start/End-Date gebaut.
    """
    from datetime import date

    raw_params: TourParameters | None = getattr(tour, "parameters", None)

    if raw_params is None or not isinstance(raw_params, TourParameters):
        start = getattr(tour, "start_date", None) or date.today()
        end = getattr(tour, "end_date", None) or date.today()
        raw_params = TourParameters(start_date=start, end_date=end)

    if body.constraint_weights is not None:
        raw_params = raw_params.model_copy(
            update={"constraint_weights": body.constraint_weights.model_dump()}
        )
    return raw_params
