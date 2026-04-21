"""Solver-Celery-Task — führt den VRPTW-Solver asynchron aus.

Flow:
  1. Task startet → DB-Status: running
  2. Venue-Daten + Fixed-Shows aus Supabase laden
  3. Distance-Matrix via RoutingClient holen (Redis-Cache first)
  4. SolverAdapter.run_solver() aufrufen
  5. DB-Status: succeeded + Result schreiben
  6. Bei Fehler: DB-Status: failed + Error-Details

Fortschritts-Updates via self.update_state(state="PROGRESS") für Polling.
"""
from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

_PROGRESS_LOADING = "Venue-Daten und Distance-Matrix werden geladen"
_PROGRESS_SOLVING = "Solver läuft"


@celery_app.task(name="tasks.run_solver", bind=True)
def run_solver(
    self: Any,
    tour_id: str,
    user_id: str,
    config_json: dict[str, Any],
    timeout_s: int = 60,
) -> dict[str, Any]:
    """Führt den Route-Solver für eine Tour asynchron aus.

    Schreibt Job-Status-Updates in die `jobs`-Tabelle via synchronem Supabase-Client
    (Celery-Tasks laufen in einem eigenen Thread-Pool ohne asyncio-Event-Loop).
    """
    import asyncio

    from supabase import create_client

    from app.config import get_settings
    from app.repositories.job_repository import JobRepository
    from app.schemas.job import JobStatus

    settings = get_settings()

    # Synchroner Supabase-Client für den Celery-Task-Kontext
    db = create_client(settings.supabase_url, settings.supabase_service_role_key)

    job_repo = JobRepository(db)  # type: ignore[arg-type]
    job_id = self.request.id

    async def _run() -> dict[str, Any]:
        # Schritt 1: Status → running
        await job_repo.update_status(
            job_id=job_id,
            status=JobStatus.RUNNING,
            started_at=datetime.now(UTC),
        )
        self.update_state(
            state="PROGRESS",
            meta={"step": _PROGRESS_LOADING, "percent": 10},
        )

        # Schritt 2: Venue-Daten laden
        venues_resp = await db.table("venues").select("*").eq("user_id", user_id).execute()
        venues = venues_resp.data or []

        shows_resp = (
            await db.table("shows")
            .select("*")
            .eq("tour_id", tour_id)
            .eq("is_fixed", True)
            .execute()
        )
        fixed_shows = shows_resp.data or []

        self.update_state(
            state="PROGRESS",
            meta={"step": _PROGRESS_LOADING, "percent": 30},
        )

        # Schritt 3: Distance-Matrix (lazy import um App-Start sauber zu halten)
        from app.services.cache_service import CacheService
        from app.services.routing.client import RoutingClient
        from app.services.routing.schemas import Coordinate, MatrixRequest

        cache = CacheService(settings.redis_url)
        routing_client = RoutingClient(
            self_hosted_url=settings.osrm_url,
            cloud_fallback_url=settings.osrm_cloud_fallback_url,
        )

        venue_ids = [str(v["id"]) for v in venues]
        matrix: object | None = None

        if venue_ids:
            matrix = await cache.get_matrix_cache(venue_ids, venue_ids)
            if matrix is None:
                coords = [
                    Coordinate(lat=float(v["lat"]), lon=float(v["lon"]))
                    for v in venues
                    if v.get("lat") and v.get("lon")
                ]
                if coords:
                    req = MatrixRequest(sources=coords, destinations=coords)
                    matrix = await routing_client.matrix(req)
                    await cache.set_matrix_cache(venue_ids, venue_ids, matrix)  # type: ignore[arg-type]

        self.update_state(
            state="PROGRESS",
            meta={"step": _PROGRESS_SOLVING, "percent": 60},
        )

        # Schritt 4: Solver aufrufen
        from packages.solver.solver.adapter import SolverAdapter  # type: ignore[import]

        adapter = SolverAdapter()
        result = adapter.run_solver(
            tour_id=tour_id,
            venues=venues,
            fixed_shows=fixed_shows,
            config=config_json,
            distance_matrix=matrix,
            timeout_s=timeout_s,
        )

        self.update_state(
            state="PROGRESS",
            meta={"step": "Ergebnis wird gespeichert", "percent": 95},
        )

        # Schritt 5: Status → succeeded
        await job_repo.update_status(
            job_id=job_id,
            status=JobStatus.SUCCESS,
            result=result,
            finished_at=datetime.now(UTC),
        )
        logger.info("Solver-Task %s für Tour %s erfolgreich", job_id, tour_id)
        return result

    async def _fail(exc: Exception) -> None:
        from app.schemas.job import JobStatus

        error_msg = f"{type(exc).__name__}: {exc}"
        logger.exception("Solver-Task %s fehlgeschlagen: %s", job_id, error_msg)
        try:
            await job_repo.update_status(
                job_id=job_id,
                status=JobStatus.FAILED,
                error=error_msg,
                finished_at=datetime.now(UTC),
            )
        except Exception as update_exc:
            logger.error("Job-Status-Update nach Fehler schlug fehl: %s", update_exc)

    try:
        return asyncio.run(_run())
    except Exception as exc:
        asyncio.run(_fail(exc))
        raise
