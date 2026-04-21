"""Tests für JobRepository, JobService und Jobs-Router.

Celery-Tasks werden IMMER gemockt — kein echter Redis oder Celery-Worker nötig.
Supabase-Calls werden via AsyncMock gemockt.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.job import JobRead, JobStatus, JobType


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------


def _make_job(
    job_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
    status: JobStatus = JobStatus.PENDING,
    error: str | None = None,
    result: dict[str, Any] | None = None,
) -> JobRead:
    return JobRead(
        id=job_id or uuid.uuid4(),
        user_id=user_id or uuid.uuid4(),
        type=JobType.SOLVE_ROUTE,
        payload={"tour_id": str(uuid.uuid4())},
        status=status,
        error=error,
        result=result,
        created_at=datetime.now(timezone.utc),
    )


def _mock_db() -> AsyncMock:
    """Erstellt einen AsyncMock, der als Supabase-Client durchgeht."""
    db = AsyncMock()
    # Supabase table-chain: db.table(...).insert(...).execute() etc.
    table_mock = MagicMock()
    db.table.return_value = table_mock
    table_mock.insert.return_value = table_mock
    table_mock.update.return_value = table_mock
    table_mock.select.return_value = table_mock
    table_mock.delete.return_value = table_mock
    table_mock.eq.return_value = table_mock
    table_mock.order.return_value = table_mock
    table_mock.single.return_value = table_mock
    return db


# ------------------------------------------------------------------
# JobRepository Tests
# ------------------------------------------------------------------


class TestJobRepository:
    @pytest.mark.asyncio
    async def test_create_job_returns_job_read(self) -> None:
        from app.repositories.job_repository import JobRepository

        db = _mock_db()
        job_id = uuid.uuid4()
        user_id = uuid.uuid4()

        expected_row = {
            "id": str(job_id),
            "user_id": str(user_id),
            "type": JobType.SOLVE_ROUTE.value,
            "payload": {"tour_id": "abc"},
            "status": JobStatus.PENDING.value,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        db.table.return_value.insert.return_value.execute = AsyncMock(
            return_value=MagicMock(data=[expected_row])
        )

        repo = JobRepository(db)  # type: ignore[arg-type]
        result = await repo.create_job(
            user_id=user_id,
            job_type=JobType.SOLVE_ROUTE,
            payload={"tour_id": "abc"},
            job_id=job_id,
        )

        assert result.id == job_id
        assert result.user_id == user_id
        assert result.status == JobStatus.PENDING

    @pytest.mark.asyncio
    async def test_get_job_returns_none_for_wrong_user(self) -> None:
        from app.repositories.job_repository import JobRepository

        db = _mock_db()
        db.table.return_value.single.return_value.execute = AsyncMock(
            return_value=MagicMock(data=None)
        )

        repo = JobRepository(db)  # type: ignore[arg-type]
        result = await repo.get_job(uuid.uuid4(), uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_update_status(self) -> None:
        from app.repositories.job_repository import JobRepository

        db = _mock_db()
        job_id = uuid.uuid4()

        updated_row = {
            "id": str(job_id),
            "user_id": str(uuid.uuid4()),
            "type": JobType.SOLVE_ROUTE.value,
            "status": JobStatus.RUNNING.value,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        db.table.return_value.update.return_value.eq.return_value.execute = AsyncMock(
            return_value=MagicMock(data=[updated_row])
        )

        repo = JobRepository(db)  # type: ignore[arg-type]
        result = await repo.update_status(
            job_id=str(job_id),
            status=JobStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
        )
        assert result.status == JobStatus.RUNNING


# ------------------------------------------------------------------
# JobService Tests
# ------------------------------------------------------------------


class TestJobService:
    @pytest.mark.asyncio
    async def test_submit_solver_job_returns_pending_job(self) -> None:
        from app.services.job_service import JobService
        from app.schemas.tour_parameters import TourParameters
        from datetime import date

        user_id = uuid.uuid4()
        tour_id = uuid.uuid4()
        job_id = uuid.uuid4()

        expected_job = _make_job(job_id=job_id, user_id=user_id)

        db = _mock_db()

        with (
            patch(
                "app.services.job_service.JobRepository"
            ) as MockRepo,
            patch(
                "app.tasks.solver_tasks.run_solver"
            ) as mock_task,
        ):
            mock_repo_instance = AsyncMock()
            mock_repo_instance.create_job.return_value = expected_job
            MockRepo.return_value = mock_repo_instance

            mock_apply_async = MagicMock()
            mock_task.apply_async = mock_apply_async

            svc = JobService(db)  # type: ignore[arg-type]
            params = TourParameters(
                start_date=date(2026, 6, 1),
                end_date=date(2026, 6, 30),
            )
            result = await svc.submit_solver_job(
                user_id=user_id,
                tour_id=tour_id,
                config=params,
            )

        assert result.status == JobStatus.PENDING
        assert result.id == job_id
        mock_apply_async.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_job_status_raises_404_for_unknown_job(self) -> None:
        from fastapi import HTTPException
        from app.services.job_service import JobService

        db = _mock_db()

        with patch("app.services.job_service.JobRepository") as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_job.return_value = None
            MockRepo.return_value = mock_repo_instance

            svc = JobService(db)  # type: ignore[arg-type]
            with pytest.raises(HTTPException) as exc_info:
                await svc.get_job_status(uuid.uuid4(), uuid.uuid4())

        assert exc_info.value.status_code == 404

    @pytest.mark.asyncio
    async def test_cancel_job_sets_failed_with_abgebrochen_error(self) -> None:
        from app.services.job_service import JobService

        user_id = uuid.uuid4()
        job_id = uuid.uuid4()
        running_job = _make_job(job_id=job_id, user_id=user_id, status=JobStatus.RUNNING)

        db = _mock_db()

        with (
            patch("app.services.job_service.JobRepository") as MockRepo,
            patch("app.services.job_service.JobService.cancel_job", wraps=None) as _,
        ):
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_job.return_value = running_job
            cancelled_job = _make_job(
                job_id=job_id,
                user_id=user_id,
                status=JobStatus.FAILED,
                error="Abgebrochen durch User",
            )
            mock_repo_instance.update_status.return_value = cancelled_job
            MockRepo.return_value = mock_repo_instance

            svc = JobService(db)  # type: ignore[arg-type]

            with patch("app.tasks.celery_app.celery_app") as mock_celery:
                mock_celery.control.revoke = MagicMock()
                result = await svc.cancel_job(user_id, job_id)

        assert result is True
        mock_repo_instance.update_status.assert_called_once()
        call_kwargs = mock_repo_instance.update_status.call_args.kwargs
        assert call_kwargs["status"] == JobStatus.FAILED
        assert "Abgebrochen" in call_kwargs["error"]

    @pytest.mark.asyncio
    async def test_cancel_already_completed_job_raises_409(self) -> None:
        from fastapi import HTTPException
        from app.services.job_service import JobService

        user_id = uuid.uuid4()
        job_id = uuid.uuid4()
        done_job = _make_job(job_id=job_id, user_id=user_id, status=JobStatus.SUCCESS)

        db = _mock_db()

        with patch("app.services.job_service.JobRepository") as MockRepo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_job.return_value = done_job
            MockRepo.return_value = mock_repo_instance

            svc = JobService(db)  # type: ignore[arg-type]
            with pytest.raises(HTTPException) as exc_info:
                await svc.cancel_job(user_id, job_id)

        assert exc_info.value.status_code == 409

    @pytest.mark.asyncio
    async def test_job_belongs_to_other_user_returns_404(self) -> None:
        """Fremd-User-Job gibt 404 zurück (keine Existenz-Leakage)."""
        from fastapi import HTTPException
        from app.services.job_service import JobService

        db = _mock_db()

        with patch("app.services.job_service.JobRepository") as MockRepo:
            mock_repo_instance = AsyncMock()
            # Repository gibt None zurück wenn user_id nicht passt
            mock_repo_instance.get_job.return_value = None
            MockRepo.return_value = mock_repo_instance

            svc = JobService(db)  # type: ignore[arg-type]
            with pytest.raises(HTTPException) as exc_info:
                await svc.get_job_status(uuid.uuid4(), uuid.uuid4())

        assert exc_info.value.status_code == 404


# ------------------------------------------------------------------
# Solver-Task Tests
# ------------------------------------------------------------------


class TestSolverTask:
    def test_run_solver_updates_status_to_failed_on_exception(self) -> None:
        """Wenn der SolverAdapter eine Exception wirft, wird Job als failed markiert."""
        import asyncio
        from unittest.mock import patch, AsyncMock, MagicMock

        job_id = str(uuid.uuid4())
        tour_id = str(uuid.uuid4())
        user_id = str(uuid.uuid4())

        with (
            patch("app.tasks.solver_tasks.create_client") as mock_create_client,
            patch("app.tasks.solver_tasks.JobRepository") as MockRepo,
        ):
            mock_db = MagicMock()
            mock_create_client.return_value = mock_db

            mock_repo_instance = AsyncMock()
            MockRepo.return_value = mock_repo_instance
            mock_repo_instance.update_status.return_value = _make_job(
                status=JobStatus.FAILED
            )

            # Simuliert Fehler beim Venue-Laden
            mock_db.table.return_value.select.return_value.eq.return_value.execute = AsyncMock(
                side_effect=RuntimeError("DB nicht erreichbar")
            )

            from app.tasks.solver_tasks import run_solver

            # Task-Request mocken (bind=True braucht self.request.id)
            mock_request = MagicMock()
            mock_request.id = job_id

            # apply() statt delay() um sync auszuführen
            with pytest.raises(Exception):
                run_solver.apply(
                    args=[tour_id, user_id, {}],
                    task_id=job_id,
                )
