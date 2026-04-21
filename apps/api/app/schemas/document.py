"""Document-Schemas (PDF/XLSX/DOCX uploads)."""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from app.schemas.common import BaseSchema, Pagination


class DocumentType(StrEnum):
    VENUE_CONTRACT = "venue_contract"
    TECH_RIDER = "tech_rider"
    TICKETING_REPORT = "ticketing_report"
    OTHER = "other"


class ExtractionStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class RelatedEntityType(StrEnum):
    VENUE = "venue"
    TOUR = "tour"
    SHOW = "show"


class DocumentUpload(BaseSchema):
    """Metadaten-Payload für `POST /documents/upload` (multipart/form-data)."""

    document_type: DocumentType
    related_entity_type: RelatedEntityType | None = None
    related_entity_id: UUID | None = None


class DocumentRead(BaseSchema):
    id: UUID
    user_id: UUID
    filename: str
    storage_path: str
    file_size_bytes: int | None = None
    mime_type: str | None = None
    document_type: DocumentType
    related_entity_type: RelatedEntityType | None = None
    related_entity_id: UUID | None = None
    raw_text: str | None = None
    extraction_status: ExtractionStatus = ExtractionStatus.PENDING
    uploaded_at: datetime


Document = DocumentRead


class DocumentPage(BaseSchema):
    items: list[DocumentRead]
    pagination: Pagination
