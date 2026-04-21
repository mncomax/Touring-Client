"""Deal-Extraction-Schemas.

Human-in-the-Loop: LLM extrahiert Felder (mit Confidence + Source-Snippet),
User bestätigt via `approve`. Vor der Bestätigung werden KEINE Writes
auf `venues` durchgeführt.
"""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema, Pagination


class DealExtractionStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    CONFIRMED = "confirmed"
    # `applied` wird gesetzt wenn approve_extraction die Venue-Felder persistiert hat.
    APPLIED = "applied"
    REJECTED = "rejected"


class DealExtractionField(BaseSchema):
    """Ein extrahiertes Feld inkl. Confidence und Quellenangabe."""

    value: Any = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    source_snippet: str | None = None


class DealExtractionRead(BaseSchema):
    id: UUID
    document_id: UUID
    venue_id: UUID | None = None
    extracted_data: dict[str, DealExtractionField]
    status: DealExtractionStatus = DealExtractionStatus.PENDING_REVIEW
    reviewed_by: UUID | None = None
    reviewed_at: datetime | None = None
    llm_model: str | None = None
    llm_cost_usd: float | None = None
    created_at: datetime


DealExtraction = DealExtractionRead


class DealExtractionPage(BaseSchema):
    items: list[DealExtractionRead]
    pagination: Pagination


class DealExtractionApprove(BaseSchema):
    """Payload für `POST /deal-extractions/{id}/approve`."""

    venue_id: UUID | None = None
    confirmed_data: dict[str, Any]


class DealExtractionReject(BaseSchema):
    reason: str | None = None
