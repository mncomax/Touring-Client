"""DocumentService — Business-Logic für Dokumenten-Upload und Text-Extraktion.

Flow:
  upload_document → validate → Storage-Upload → DB-Eintrag
  extract_text    → Storage-Download → Parser-Dispatch → Truncation
  trigger_extraction_job → Job-DB-Eintrag → Celery-Task enqueue
"""
from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

import structlog

from app.repositories.document_repository import DocumentRepository
from app.schemas.document import DocumentRead, DocumentType, ExtractionStatus, RelatedEntityType
from app.schemas.job import JobRead, JobStatus, JobType
from app.services.exceptions import (
    DocumentNotFoundError,
    DocumentParseError,
    FileTooLargeError,
    UnsupportedMimeTypeError,
)

if TYPE_CHECKING:
    from fastapi import UploadFile

_logger = structlog.get_logger(__name__)

_ALLOWED_MIME_TYPES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "text/csv",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
)

_MAX_FILE_SIZE = FileTooLargeError.MAX_SIZE_BYTES
_MAX_TEXT_CHARS = 100_000


class DocumentService:
    """Geschäftslogik rund um Dokument-Upload, Text-Extraktion und Job-Steuerung."""

    def __init__(self, repo: DocumentRepository) -> None:
        self._repo = repo

    # ------------------------------------------------------------------
    # Upload
    # ------------------------------------------------------------------

    async def upload_document(
        self,
        user_id: UUID,
        file: "UploadFile",
        venue_id: UUID | None = None,
        document_type: DocumentType = DocumentType.OTHER,
        related_entity_type: RelatedEntityType | None = None,
        related_entity_id: UUID | None = None,
    ) -> DocumentRead:
        content_type = file.content_type or ""
        if content_type not in _ALLOWED_MIME_TYPES:
            raise UnsupportedMimeTypeError(content_type)

        file_bytes = await file.read()

        if len(file_bytes) > _MAX_FILE_SIZE:
            raise FileTooLargeError(len(file_bytes))

        filename = file.filename or "upload"
        storage_path = f"{user_id}/documents/{uuid4()}-{filename}"

        await self._repo.upload_to_storage(storage_path, file_bytes, content_type)

        # venue_id ist ein Shortcut: setzt related_entity_type automatisch
        eff_entity_type = related_entity_type
        eff_entity_id = related_entity_id
        if venue_id is not None and eff_entity_type is None:
            eff_entity_type = RelatedEntityType.VENUE
            eff_entity_id = venue_id

        db_data: dict[str, object] = {
            "filename": filename,
            "storage_path": storage_path,
            "file_size_bytes": len(file_bytes),
            "mime_type": content_type,
            "document_type": document_type.value,
            "extraction_status": ExtractionStatus.PENDING.value,
        }
        if eff_entity_type is not None:
            db_data["related_entity_type"] = eff_entity_type.value
        if eff_entity_id is not None:
            db_data["related_entity_id"] = str(eff_entity_id)

        doc = await self._repo.create(user_id, db_data)
        _logger.info(
            "document.uploaded",
            doc_id=str(doc.id),
            filename=filename,
            mime_type=content_type,
            size_bytes=len(file_bytes),
        )
        return doc

    # ------------------------------------------------------------------
    # Text-Extraktion
    # ------------------------------------------------------------------

    async def extract_text(self, document_id: UUID) -> str:
        """Lädt Datei aus Storage und extrahiert Text je nach MIME-Type.

        Returns höchstens _MAX_TEXT_CHARS Zeichen; der Rest wird abgeschnitten
        und im Log vermerkt.
        """
        doc = await self._repo.get_by_id_internal(document_id)
        if doc is None:
            raise DocumentNotFoundError(str(document_id))

        file_bytes = await self._repo.download_from_storage(doc.storage_path)

        mime = (doc.mime_type or "").lower()
        try:
            if mime == "application/pdf":
                text = _extract_pdf(file_bytes, doc.filename)
            elif mime == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":
                text = _extract_xlsx(file_bytes, doc.filename)
            elif mime == "text/csv":
                text = _extract_csv(file_bytes, doc.filename)
            elif mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                text = _extract_docx(file_bytes, doc.filename)
            elif mime == "application/msword":
                raise DocumentParseError(
                    doc.filename,
                    "Älteres .doc-Format wird nicht unterstützt. Bitte als .docx exportieren.",
                )
            else:
                raise DocumentParseError(doc.filename, f"Unbekannter MIME-Type: {mime}")
        except DocumentParseError:
            raise
        except Exception as exc:
            raise DocumentParseError(doc.filename, str(exc)) from exc

        if len(text) > _MAX_TEXT_CHARS:
            _logger.warning(
                "document.extract_text.truncated",
                doc_id=str(document_id),
                original_chars=len(text),
                truncated_to=_MAX_TEXT_CHARS,
            )
            text = text[:_MAX_TEXT_CHARS]

        return text

    # ------------------------------------------------------------------
    # Job-Trigger
    # ------------------------------------------------------------------

    async def trigger_extraction_job(
        self, user_id: UUID, document_id: UUID
    ) -> JobRead:
        """Legt Job-Eintrag in DB an und enqueued Celery-Task."""
        from app.tasks.celery_app import celery_app  # late import um Startup-Fehler zu vermeiden

        job_payload: dict[str, object] = {
            "user_id": str(user_id),
            "type": JobType.PARSE_DOCUMENT.value,
            "status": JobStatus.PENDING.value,
            "payload": {
                "document_id": str(document_id),
                "user_id": str(user_id),
            },
        }
        job_row = await self._repo.create_job(job_payload)

        celery_app.send_task(
            "tasks.parse_document",
            kwargs={
                "document_id": str(document_id),
                "user_id": str(user_id),
                "job_id": str(job_row["id"]),
            },
        )

        _logger.info(
            "document.extraction_job.queued",
            job_id=str(job_row["id"]),
            doc_id=str(document_id),
        )
        return JobRead.model_validate(job_row)


# ------------------------------------------------------------------
# Parser-Funktionen (rein synchron, damit sie auch im Celery-Kontext laufen)
# ------------------------------------------------------------------


def _extract_pdf(data: bytes, filename: str) -> str:
    try:
        import pypdf  # noqa: PLC0415
    except ImportError as exc:
        raise DocumentParseError(filename, "pypdf nicht installiert.") from exc

    reader = pypdf.PdfReader(io.BytesIO(data))
    parts: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        parts.append(page_text)
    return "\n".join(parts)


def _extract_xlsx(data: bytes, filename: str) -> str:
    try:
        import openpyxl  # noqa: PLC0415
    except ImportError as exc:
        raise DocumentParseError(filename, "openpyxl nicht installiert.") from exc

    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    parts: list[str] = []
    for sheet in wb.worksheets:
        parts.append(f"=== Sheet: {sheet.title} ===")
        for row in sheet.iter_rows(values_only=True):
            row_str = "\t".join(
                str(cell) if cell is not None else "" for cell in row
            )
            parts.append(row_str)
    return "\n".join(parts)


def _extract_csv(data: bytes, filename: str) -> str:
    try:
        text = data.decode("utf-8", errors="replace")
    except Exception as exc:
        raise DocumentParseError(filename, f"CSV-Dekodierung fehlgeschlagen: {exc}") from exc

    reader = csv.reader(io.StringIO(text))
    return "\n".join("\t".join(row) for row in reader)


def _extract_docx(data: bytes, filename: str) -> str:
    try:
        import docx  # noqa: PLC0415 (python-docx)
    except ImportError as exc:
        raise DocumentParseError(filename, "python-docx nicht installiert.") from exc

    doc = docx.Document(io.BytesIO(data))
    parts: list[str] = [p.text for p in doc.paragraphs if p.text]

    for table in doc.tables:
        for row in table.rows:
            parts.append("\t".join(cell.text for cell in row.cells))

    return "\n".join(parts)
