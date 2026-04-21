"""Repository für `deal_extractions`-Tabelle.

Ausschließlich Data-Access — keine Business-Logic. Business-Logic gehört in
`ExtractionService`. Alle DB-Calls gehen über den Supabase-AsyncClient.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

import structlog

from app.repositories.base import BaseRepository
from app.schemas.deal_extraction import (
    DealExtractionField,
    DealExtractionRead,
    DealExtractionStatus,
)

_logger = structlog.get_logger(__name__)


def _row_to_read(row: dict[str, Any]) -> DealExtractionRead:
    """Konvertiert eine Supabase-Row in `DealExtractionRead`."""
    raw_data: Any = row.get("extracted_data", {})
    if isinstance(raw_data, str):
        raw_data = json.loads(raw_data)

    extracted_data: dict[str, DealExtractionField] = {}
    if isinstance(raw_data, dict):
        for field_name, raw_field in raw_data.items():
            if isinstance(raw_field, dict) and "confidence" in raw_field:
                extracted_data[field_name] = DealExtractionField(
                    value=raw_field.get("value"),
                    confidence=float(raw_field["confidence"]),
                    source_snippet=raw_field.get("source_snippet"),
                )

    return DealExtractionRead(
        id=UUID(str(row["id"])),
        document_id=UUID(str(row["document_id"])),
        venue_id=UUID(str(row["venue_id"])) if row.get("venue_id") else None,
        extracted_data=extracted_data,
        status=DealExtractionStatus(row.get("status", "pending_review")),
        reviewed_by=UUID(str(row["reviewed_by"])) if row.get("reviewed_by") else None,
        reviewed_at=row.get("reviewed_at"),
        llm_model=row.get("llm_model"),
        llm_cost_usd=float(row["llm_cost_usd"]) if row.get("llm_cost_usd") else None,
        created_at=row["created_at"],
    )


class DealExtractionRepository(BaseRepository):
    """Data-Access für `deal_extractions`-Tabelle."""

    TABLE = "deal_extractions"

    async def create(
        self,
        user_id: UUID,
        document_id: UUID,
        extracted_data: dict[str, DealExtractionField],
        venue_id: UUID | None = None,
        llm_model: str | None = None,
        llm_cost_usd: float | None = None,
    ) -> DealExtractionRead:
        """Legt einen neuen Extraction-Eintrag mit Status `pending_review` an."""
        serialized: dict[str, Any] = {
            k: {
                "value": v.value,
                "confidence": v.confidence,
                "source_snippet": v.source_snippet,
            }
            for k, v in extracted_data.items()
        }
        payload: dict[str, Any] = {
            "document_id": str(document_id),
            "extracted_data": serialized,
            "status": DealExtractionStatus.PENDING_REVIEW,
            "llm_model": llm_model,
            "llm_cost_usd": llm_cost_usd,
        }
        if venue_id is not None:
            payload["venue_id"] = str(venue_id)

        response = await self._db.table(self.TABLE).insert(payload).execute()
        row: dict[str, Any] = response.data[0]
        _logger.info(
            "deal_extraction.created",
            extraction_id=row["id"],
            user_id=str(user_id),
            document_id=str(document_id),
        )
        return _row_to_read(row)

    async def get_by_id(
        self, user_id: UUID, extraction_id: UUID
    ) -> DealExtractionRead | None:
        """Lädt eine Extraction per ID. RLS stellt sicher, dass nur eigene Records gelesen werden."""
        response = (
            await self._db.table(self.TABLE)
            .select("*")
            .eq("id", str(extraction_id))
            .maybe_single()
            .execute()
        )
        if response.data is None:
            return None
        return _row_to_read(response.data)

    async def list_extractions(
        self,
        user_id: UUID,
        document_id: UUID | None = None,
        status: DealExtractionStatus | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> list[DealExtractionRead]:
        """Gibt paginierte Liste von Extractions zurück (RLS filtert auf user_id)."""
        query = self._db.table(self.TABLE).select("*").order("created_at", desc=True)
        if document_id is not None:
            query = query.eq("document_id", str(document_id))
        if status is not None:
            query = query.eq("status", status.value)
        query = self._apply_pagination(query, page, page_size)
        response = await query.execute()
        return [_row_to_read(row) for row in (response.data or [])]

    async def update_status(
        self,
        extraction_id: UUID,
        status: DealExtractionStatus,
        reviewed_by: UUID | None = None,
        reviewed_at: datetime | None = None,
        venue_id: UUID | None = None,
    ) -> DealExtractionRead:
        """Aktualisiert Status (und optionale Review-Metadaten) einer Extraction."""
        payload: dict[str, Any] = {"status": status.value}
        if reviewed_by is not None:
            payload["reviewed_by"] = str(reviewed_by)
        if reviewed_at is not None:
            payload["reviewed_at"] = reviewed_at.isoformat()
        if venue_id is not None:
            payload["venue_id"] = str(venue_id)

        response = (
            await self._db.table(self.TABLE)
            .update(payload)
            .eq("id", str(extraction_id))
            .execute()
        )
        return _row_to_read(response.data[0])
