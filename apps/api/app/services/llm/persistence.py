"""Persistenz für LLM-Call-Metadaten (Cost-Tracking, Audit).

Schreibt einen Eintrag in die Supabase-Tabelle `llm_calls`.
Der Supabase-Client wird injiziert (Hexagonal / Testability).
Wichtig: NIEMALS den Raw-Prompt persistieren — nur Hash + Token-Counts.
"""
from __future__ import annotations

from typing import Any, Protocol
from uuid import UUID

import structlog

from .schemas import LlmCallResult

_logger = structlog.get_logger(__name__)


class SupabaseLike(Protocol):
    """Minimales Protokoll für den Supabase-Client (ermöglicht Mocks in Tests)."""

    def table(self, name: str) -> Any: ...


async def record_call(
    supabase_client: SupabaseLike,
    user_id: UUID,
    result: LlmCallResult,
    task_type: str,
) -> UUID:
    """Persistiert einen LLM-Call und liefert die erzeugte Row-UUID zurück.

    Die Tabelle `llm_calls` wird in Wave 1b / Supabase-Migration angelegt.
    """
    payload: dict[str, Any] = {
        "user_id": str(user_id),
        "task_type": task_type,
        "model": result.model_used,
        "prompt_tokens": result.input_tokens,
        "completion_tokens": result.output_tokens,
        "cost_usd": round(result.cost_usd, 6),
        "confidence": result.confidence_score,
        "elapsed_ms": result.latency_ms,
        "raw_response_id": result.raw_response_id,
    }

    response = supabase_client.table("llm_calls").insert(payload).execute()
    # Supabase-Python gibt eine .data-Liste zurück, je nach Version sync oder awaitable.
    data = getattr(response, "data", None)
    if data and isinstance(data, list) and data:
        row_id_raw = data[0].get("id")
        if row_id_raw:
            row_id = UUID(str(row_id_raw))
            _logger.info(
                "llm.call.persisted",
                row_id=str(row_id),
                user_id=str(user_id),
                task_type=task_type,
                model=result.model_used,
                cost_usd=payload["cost_usd"],
            )
            return row_id

    raise RuntimeError("Supabase insert in 'llm_calls' returned no row id.")
