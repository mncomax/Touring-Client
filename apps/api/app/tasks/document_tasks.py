"""Celery-Tasks für Dokument-Verarbeitung.

parse_document:
  1. Text-Extraktion aus Storage
  2. Document-Status → SUCCESS
  3. Enqueue tasks.extract_deals (LLM-Extraction)
  4. Bei Fehler: Status → FAILED, Job-Error setzen
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import structlog

from app.tasks.celery_app import celery_app

_logger = structlog.get_logger(__name__)


@celery_app.task(name="tasks.parse_document", bind=True, max_retries=3)  # type: ignore[misc]
def parse_document(
    self: object,
    document_id: str,
    user_id: str,
    job_id: str | None = None,
) -> dict[str, object]:
    """Parst ein Dokument und extrahiert den Volltext.

    Stub: Verbindet sich zur Laufzeit mit Supabase und Celery-Broker.
    Kein echter Redis-Call in Unit-Tests (wird dort gemockt).
    """
    return asyncio.run(
        _run_parse_document(document_id=document_id, user_id=user_id, job_id=job_id)
    )


async def _run_parse_document(
    document_id: str,
    user_id: str,
    job_id: str | None,
) -> dict[str, object]:
    from uuid import UUID

    from supabase import acreate_client

    from app.config import get_settings
    from app.repositories.document_repository import DocumentRepository
    from app.schemas.document import ExtractionStatus
    from app.services.document_service import DocumentService
    from app.services.exceptions import DocumentParseError

    settings = get_settings()
    client = await acreate_client(settings.supabase_url, settings.supabase_service_role_key)
    repo = DocumentRepository(client)
    service = DocumentService(repo)

    doc_uuid = UUID(document_id)

    if job_id is not None:
        await repo.update_job(job_id, {"status": "running", "started_at": _now_iso()})

    try:
        raw_text = await service.extract_text(doc_uuid)
        await repo.update_raw_text(doc_uuid, raw_text)
        await repo.update_status(doc_uuid, ExtractionStatus.SUCCESS)

        if job_id is not None:
            await repo.update_job(
                job_id,
                {
                    "status": "success",
                    "completed_at": _now_iso(),
                    "result": {"chars_extracted": len(raw_text)},
                },
            )

        # Enqueue LLM-Deal-Extraction (Stub: Task existiert noch nicht)
        celery_app.send_task(
            "tasks.extract_deals",
            kwargs={"document_id": document_id, "user_id": user_id},
        )

        _logger.info(
            "tasks.parse_document.success",
            document_id=document_id,
            chars=len(raw_text),
        )
        return {"status": "success", "chars_extracted": len(raw_text)}

    except (DocumentParseError, Exception) as exc:
        _logger.error("tasks.parse_document.failed", document_id=document_id, reason=str(exc))
        await repo.update_status(doc_uuid, ExtractionStatus.FAILED)

        if job_id is not None:
            await repo.update_job(
                job_id,
                {
                    "status": "failed",
                    "completed_at": _now_iso(),
                    "error": str(exc),
                },
            )
        raise


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()
