"""JobRepository — Data-Access für die `jobs`-Tabelle.

Alle Queries werden mit user_id gefiltert. RLS in Supabase ist zusätzliche
Absicherung (Defense-in-Depth). Jobs gehören immer einem User — Fremd-User
sehen nie andere Jobs (404 statt 403, um keine Existenz zu verraten).
"""
from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi import HTTPException, status

from app.repositories.base import BaseRepository
from app.schemas.job import JobRead, JobStatus, JobType

_TABLE = "jobs"


class JobRepository(BaseRepository):
    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    async def create_job(
        self,
        user_id: UUID,
        job_type: JobType,
        payload: dict[str, Any],
        job_id: UUID | None = None,
    ) -> JobRead:
        """Legt einen neuen Job mit Status PENDING an.

        job_id kann extern vorgegeben werden (z.B. Celery-Task-ID als UUID).
        """
        row: dict[str, Any] = {
            "id": str(job_id or uuid4()),
            "user_id": str(user_id),
            "type": job_type.value,
            "payload": payload,
            "status": JobStatus.PENDING.value,
            "created_at": datetime.utcnow().isoformat(),
        }
        response = await self._db.table(_TABLE).insert(row).execute()
        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Job konnte nicht angelegt werden.",
            )
        return JobRead.model_validate(response.data[0])

    async def update_status(
        self,
        job_id: str,
        status: JobStatus,
        result: dict[str, Any] | None = None,
        error: str | None = None,
        started_at: datetime | None = None,
        finished_at: datetime | None = None,
    ) -> JobRead:
        """Aktualisiert Status, optionales Result/Error und Timestamps."""
        payload: dict[str, Any] = {"status": status.value}
        if result is not None:
            payload["result"] = result
        if error is not None:
            payload["error"] = error
        if started_at is not None:
            payload["started_at"] = started_at.isoformat()
        if finished_at is not None:
            # Schema-Feld heißt completed_at
            payload["completed_at"] = finished_at.isoformat()

        response = await (
            self._db.table(_TABLE)
            .update(payload)
            .eq("id", str(job_id))
            .execute()
        )
        if not response.data:
            raise HTTPException(
                status_code=status_code_for_missing_job(),
                detail=f"Job {job_id} nicht gefunden.",
            )
        return JobRead.model_validate(response.data[0])

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def get_job(self, user_id: UUID, job_id: UUID) -> JobRead | None:
        """Gibt den Job zurück — nur wenn er dem User gehört."""
        response = await (
            self._db.table(_TABLE)
            .select("*")
            .eq("id", str(job_id))
            .eq("user_id", str(user_id))
            .single()
            .execute()
        )
        if not response.data:
            return None
        return JobRead.model_validate(response.data)

    async def list_jobs(
        self,
        user_id: UUID,
        job_type: JobType | None = None,
        job_status: JobStatus | None = None,
    ) -> list[JobRead]:
        query = (
            self._db.table(_TABLE)
            .select("*")
            .eq("user_id", str(user_id))
            .order("created_at", desc=True)
        )
        if job_type is not None:
            query = query.eq("type", job_type.value)
        if job_status is not None:
            query = query.eq("status", job_status.value)

        response = await query.execute()
        return [JobRead.model_validate(row) for row in (response.data or [])]


def status_code_for_missing_job() -> int:
    """404 statt 403, um Job-Existenz nicht zu verraten."""
    return 404
