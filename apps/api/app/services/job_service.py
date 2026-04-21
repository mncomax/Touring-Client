"""JobService — Business-Logic für asynchrone Hintergrund-Jobs.

Koordiniert JobRepository (DB) und Celery (Task-Queue).
Kein direkter Supabase-Zugriff hier — alles über Repository.
"""
from __future__ import annotations

import logging
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from supabase import AsyncClient

from app.repositories.job_repository import JobRepository
from app.schemas.job import JobRead, JobStatus, JobType
from app.schemas.tour_parameters import TourParameters

logger = logging.getLogger(__name__)


class JobService:
    def __init__(self, db: AsyncClient) -> None:
        self._repo = JobRepository(db)

    # ------------------------------------------------------------------
    # Solver-Job
    # ------------------------------------------------------------------

    async def submit_solver_job(
        self,
        user_id: UUID,
        tour_id: UUID,
        config: TourParameters,
    ) -> JobRead:
        """Erstellt einen neuen Solver-Job und dispatcht den Celery-Task.

        Celery-Task-ID == Job-ID, damit Status-Polling über eine einzige ID läuft.
        """
        # Lazy import: celery_app wird nicht beim App-Start geladen
        from app.tasks.solver_tasks import run_solver

        job_id = uuid4()
        job = await self._repo.create_job(
            user_id=user_id,
            job_type=JobType.SOLVE_ROUTE,
            payload={
                "tour_id": str(tour_id),
                "config": config.model_dump(mode="json"),
            },
            job_id=job_id,
        )

        run_solver.apply_async(
            args=[str(tour_id), str(user_id), config.model_dump(mode="json")],
            task_id=str(job_id),
        )

        logger.info(
            "Solver-Job %s für Tour %s (User %s) gestartet",
            job_id,
            tour_id,
            user_id,
        )
        return job

    # ------------------------------------------------------------------
    # Status-Abfrage
    # ------------------------------------------------------------------

    async def get_job_status(self, user_id: UUID, job_id: UUID) -> JobRead:
        """Gibt aktuellen Job-Status zurück.

        Merged DB-Status mit Celery-AsyncResult wenn verfügbar.
        Bei PENDING-Status prüfen wir Celery, ob der Task schon läuft.
        """
        job = await self._repo.get_job(user_id, job_id)
        if job is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job nicht gefunden.",
            )

        # Celery-State abgleichen wenn DB noch PENDING zeigt
        if job.status == JobStatus.PENDING:
            try:
                from app.tasks.celery_app import celery_app

                async_result = celery_app.AsyncResult(str(job_id))
                celery_state = async_result.state
                if celery_state == "STARTED" or celery_state == "PROGRESS":
                    # DB-Update übernimmt der Task selbst — hier nur Live-View
                    meta = async_result.info or {}
                    return job.model_copy(
                        update={
                            "status": JobStatus.RUNNING,
                            "result": meta if isinstance(meta, dict) else None,
                        }
                    )
            except Exception as exc:
                logger.debug("Celery-State-Abfrage fehlgeschlagen: %s", exc)

        return job

    # ------------------------------------------------------------------
    # Abbrechen
    # ------------------------------------------------------------------

    async def cancel_job(self, user_id: UUID, job_id: UUID) -> bool:
        """Widerruft einen laufenden Celery-Task und markiert Job als failed."""
        job = await self._repo.get_job(user_id, job_id)
        if job is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Job nicht gefunden.",
            )

        if job.status in (JobStatus.SUCCESS, JobStatus.FAILED):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Job ist bereits abgeschlossen (Status: {job.status}).",
            )

        try:
            from app.tasks.celery_app import celery_app

            celery_app.control.revoke(str(job_id), terminate=True)
        except Exception as exc:
            logger.warning("Celery-Revoke fehlgeschlagen für %s: %s", job_id, exc)

        await self._repo.update_status(
            job_id=str(job_id),
            status=JobStatus.FAILED,
            error="Abgebrochen durch User",
        )
        logger.info("Job %s durch User %s abgebrochen", job_id, user_id)
        return True

    # ------------------------------------------------------------------
    # Liste
    # ------------------------------------------------------------------

    async def list_jobs(
        self,
        user_id: UUID,
        job_type: JobType | None = None,
        job_status: JobStatus | None = None,
    ) -> list[JobRead]:
        return await self._repo.list_jobs(
            user_id=user_id,
            job_type=job_type,
            job_status=job_status,
        )
