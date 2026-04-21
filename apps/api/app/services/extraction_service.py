"""ExtractionService — orchestriert LLM-basierte Deal-Extraction (Human-in-the-Loop).

Flow:
  1. PDF-Text → LLM → strukturiertes JSON (je Feld: value + confidence + source_snippet)
  2. Extraktion wird als `pending_review` in DB gespeichert
  3. User reviewed in der UI → approve() oder reject()
  4. approve() schreibt Venue-Felder und legt Audit-Log an

KRITISCH: Das LLM schreibt NIEMALS direkt in `venues`. Jede Extraktion
durchläuft zwingend die Human-in-the-Loop-Stage.
"""
from __future__ import annotations

import statistics
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

import structlog

from app.repositories.deal_extraction_repository import DealExtractionRepository
from app.repositories.venue_repository import VenueRepository
from app.schemas.deal_extraction import (
    DealExtractionField,
    DealExtractionRead,
    DealExtractionStatus,
)
from app.schemas.venue import CountryCode, VenueCreate, VenueRead, VenueUpdate
from app.services.llm.gateway import LlmGateway
from app.services.llm.persistence import SupabaseLike, record_call
from app.services.llm.router import TaskType
from app.services.llm.schemas import ChatMessage
from app.services.prompts.deal_extraction import (
    DEAL_EXTRACTION_SCHEMA,
    DEAL_EXTRACTION_SYSTEM_PROMPT,
)

_logger = structlog.get_logger(__name__)

# Felder aus dem LLM-Output → VenueUpdate-Attribute
_FIELD_TO_VENUE_ATTR: dict[str, str] = {
    "venue_name": "name",
    "city": "city",
    "capacity": "capacity",
    "fee_eur": "rent_amount",
    "door_split_artist_pct": "door_deal_artist_percentage",
    "curfew_time": "curfew",
    "load_in_time": "load_in_time",
}


class ExtractionAlreadyProcessedError(ValueError):
    """Wird geworfen wenn approve/reject auf einer bereits abgeschlossenen Extraction aufgerufen wird."""


class ExtractionService:
    """Orchestriert die Deal-Extraction-Pipeline."""

    def __init__(
        self,
        llm_gateway: LlmGateway,
        extraction_repo: DealExtractionRepository,
        venue_repo: VenueRepository,
        supabase_client: SupabaseLike,
    ) -> None:
        self._llm = llm_gateway
        self._extraction_repo = extraction_repo
        self._venue_repo = venue_repo
        self._supabase = supabase_client

    async def extract_from_text(
        self,
        user_id: UUID,
        document_id: UUID,
        text: str,
        venue_id: UUID | None = None,
    ) -> DealExtractionRead:
        """Extrahiert Deal-Parameter via LLM aus dem übergebenen Dokumenten-Text.

        Das Ergebnis wird mit Status `pending_review` gespeichert.
        Keine Daten werden ohne User-Bestätigung persistiert.
        """
        messages = [
            ChatMessage(role="system", content=DEAL_EXTRACTION_SYSTEM_PROMPT),
            ChatMessage(
                role="user",
                content=(
                    "Extrahiere alle relevanten Deal-Parameter aus dem folgenden Text. "
                    "Wenn ein Wert nicht eindeutig erkennbar ist, lass das Feld weg. "
                    "Gib für jedes extrahierte Feld einen source_snippet (wörtliches Zitat "
                    "aus dem Original-Text) zurück.\n\n"
                    f"--- DOKUMENTENTEXT ---\n{text}\n--- ENDE ---"
                ),
            ),
        ]

        _logger.info(
            "extraction.llm_call.start",
            user_id=str(user_id),
            document_id=str(document_id),
            venue_id=str(venue_id) if venue_id else None,
        )

        result = await self._llm.complete(
            task_type=TaskType.DEAL_EXTRACTION,
            messages=messages,
            json_schema=DEAL_EXTRACTION_SCHEMA,
            temperature=0.0,
        )

        extracted_data = self._parse_llm_output(result.parsed_json or {})

        try:
            await record_call(
                supabase_client=self._supabase,
                user_id=user_id,
                result=result,
                task_type=TaskType.DEAL_EXTRACTION.value,
            )
        except Exception as exc:
            # Persistenz-Fehler beim LLM-Call-Tracking darf die Extraction nicht blockieren.
            _logger.warning("extraction.llm_call.persist_failed", error=str(exc))

        extraction = await self._extraction_repo.create(
            user_id=user_id,
            document_id=document_id,
            extracted_data=extracted_data,
            venue_id=venue_id,
            llm_model=result.model_used,
            llm_cost_usd=result.cost_usd,
        )

        overall_confidence = self._mean_confidence(extracted_data)
        _logger.info(
            "extraction.created",
            extraction_id=str(extraction.id),
            field_count=len(extracted_data),
            overall_confidence=round(overall_confidence, 3),
        )
        return extraction

    async def approve_extraction(
        self,
        user_id: UUID,
        extraction_id: UUID,
    ) -> VenueRead:
        """Bestätigt eine Extraction und schreibt die Felder in das zugehörige Venue.

        Raises:
            ValueError: Wenn Extraction nicht gefunden wird.
            ExtractionAlreadyProcessedError: Wenn Status nicht mehr `pending_review` ist.
        """
        extraction = await self._extraction_repo.get_by_id(user_id, extraction_id)
        if extraction is None:
            raise ValueError(f"Extraction {extraction_id} nicht gefunden.")

        if extraction.status != DealExtractionStatus.PENDING_REVIEW:
            raise ExtractionAlreadyProcessedError(
                f"Extraction {extraction_id} hat Status '{extraction.status}' und kann nicht erneut bestätigt werden."
            )

        venue_update = self._map_to_venue_update(extraction.extracted_data)
        now = datetime.now(tz=timezone.utc)

        if extraction.venue_id is not None:
            venue = await self._venue_repo.update(
                user_id=user_id,
                venue_id=extraction.venue_id,
                data=venue_update,
            )
            final_venue_id = extraction.venue_id
        else:
            venue_create = self._venue_update_to_create(venue_update)
            venue = await self._venue_repo.create(user_id=user_id, data=venue_create)
            final_venue_id = venue.id

        await self._extraction_repo.update_status(
            extraction_id=extraction_id,
            status=DealExtractionStatus.APPLIED,
            reviewed_by=user_id,
            reviewed_at=now,
            venue_id=final_venue_id,
        )

        await self._write_audit_log(
            user_id=user_id,
            entity_type="venue",
            entity_id=final_venue_id,
            changes={
                k: {"new": v.value}
                for k, v in extraction.extracted_data.items()
            },
            source="llm",
        )

        _logger.info(
            "extraction.approved",
            extraction_id=str(extraction_id),
            venue_id=str(final_venue_id),
            user_id=str(user_id),
        )
        return venue

    async def reject_extraction(
        self,
        user_id: UUID,
        extraction_id: UUID,
        reason: str | None = None,
    ) -> DealExtractionRead:
        """Verwirft eine Extraction. Kein Venue wird geschrieben.

        Raises:
            ValueError: Wenn Extraction nicht gefunden wird.
            ExtractionAlreadyProcessedError: Wenn Status nicht mehr `pending_review` ist.
        """
        extraction = await self._extraction_repo.get_by_id(user_id, extraction_id)
        if extraction is None:
            raise ValueError(f"Extraction {extraction_id} nicht gefunden.")

        if extraction.status != DealExtractionStatus.PENDING_REVIEW:
            raise ExtractionAlreadyProcessedError(
                f"Extraction {extraction_id} hat Status '{extraction.status}' und kann nicht verworfen werden."
            )

        now = datetime.now(tz=timezone.utc)
        updated = await self._extraction_repo.update_status(
            extraction_id=extraction_id,
            status=DealExtractionStatus.REJECTED,
            reviewed_by=user_id,
            reviewed_at=now,
        )

        _logger.info(
            "extraction.rejected",
            extraction_id=str(extraction_id),
            user_id=str(user_id),
            reason=reason,
        )
        return updated

    # ------------------------------------------------------------------
    # Private Hilfsmethoden
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_llm_output(parsed_json: dict[str, Any]) -> dict[str, DealExtractionField]:
        """Wandelt das LLM-JSON-Output in typisierte `DealExtractionField`-Objekte um.

        Ungültige oder unvollständige Felder werden still übersprungen.
        """
        result: dict[str, DealExtractionField] = {}
        for field_name, raw in parsed_json.items():
            if not isinstance(raw, dict):
                continue
            confidence_raw = raw.get("confidence")
            if confidence_raw is None:
                continue
            try:
                confidence = float(confidence_raw)
            except (TypeError, ValueError):
                continue
            if not (0.0 <= confidence <= 1.0):
                continue
            result[field_name] = DealExtractionField(
                value=raw.get("value"),
                confidence=confidence,
                source_snippet=raw.get("source_snippet") or None,
            )
        return result

    @staticmethod
    def _mean_confidence(extracted_data: dict[str, DealExtractionField]) -> float:
        if not extracted_data:
            return 0.0
        return statistics.mean(f.confidence for f in extracted_data.values())

    @staticmethod
    def _map_to_venue_update(
        extracted_data: dict[str, DealExtractionField],
    ) -> VenueUpdate:
        """Mappt extrahierte Felder auf `VenueUpdate` (alle Felder optional)."""
        from datetime import time as dt_time

        kwargs: dict[str, Any] = {}
        for llm_field, venue_attr in _FIELD_TO_VENUE_ATTR.items():
            field = extracted_data.get(llm_field)
            if field is None or field.value is None:
                continue
            # Zeit-Felder: "HH:MM" → datetime.time
            if venue_attr in ("curfew", "load_in_time"):
                try:
                    h, m = str(field.value).split(":")
                    kwargs[venue_attr] = dt_time(int(h), int(m))
                except (ValueError, AttributeError):
                    continue
            else:
                kwargs[venue_attr] = field.value

        return VenueUpdate(**kwargs)

    @staticmethod
    def _venue_update_to_create(update: VenueUpdate) -> VenueCreate:
        """Erzeugt ein minimales `VenueCreate` aus einem `VenueUpdate`.

        Fehlende Pflichtfelder werden mit Fallback-Werten befüllt,
        damit die Extraction trotzdem angewandt werden kann.
        """
        return VenueCreate(
            name=update.name or "Unbekannte Venue",
            address=update.notes or "—",
            city=update.city or "—",
            country=update.country or CountryCode.DE,
            **{
                k: v
                for k, v in update.model_dump(exclude_none=True).items()
                if k not in ("name", "address", "city", "country")
            },
        )

    async def _write_audit_log(
        self,
        user_id: UUID,
        entity_type: str,
        entity_id: UUID,
        changes: dict[str, Any],
        source: str = "llm",
    ) -> None:
        """Schreibt einen Audit-Log-Eintrag. Fehler werden nur geloggt, nicht propagiert."""
        try:
            await self._supabase.table("audit_log").insert(
                {
                    "user_id": str(user_id),
                    "action": "update",
                    "entity_type": entity_type,
                    "entity_id": str(entity_id),
                    "changes": changes,
                    "source": source,
                }
            ).execute()
        except Exception as exc:
            _logger.warning("extraction.audit_log.failed", error=str(exc))
