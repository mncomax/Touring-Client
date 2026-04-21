"""Task-zu-Modell-Mapping (Tier-Strategie).

Siehe `docs/LLM_STRATEGY.md` für die vollständige Begründung der Tier-Einteilung.
Struktur: Jede TaskType hat ein `primary`-Modell und optional ein `fallback`-Modell.
"""
from __future__ import annotations

from enum import StrEnum
from typing import TypedDict


class TaskType(StrEnum):
    """Alle LLM-Task-Typen des Touring-Clients.

    Tier 1 (kritisch):           DEAL_EXTRACTION, ALERT_REASONING
    Tier 2 (wichtig, tolerant):  CHAT_PROPOSAL, CHAT_QUERY, EVENT_NORMALIZE
    Tier 3 (long-context / OCR): OCR_ASSIST
    Tier 4 (bulk / unkritisch):  BULK_SUMMARIZE
    """

    DEAL_EXTRACTION = "deal_extraction"
    CHAT_PROPOSAL = "chat_proposal"
    CHAT_QUERY = "chat_query"
    EVENT_NORMALIZE = "event_normalize"
    ALERT_REASONING = "alert_reasoning"
    BULK_SUMMARIZE = "bulk_summarize"
    OCR_ASSIST = "ocr_assist"


class ModelRoute(TypedDict, total=False):
    """Routing-Eintrag pro Task. `fallback` ist optional (Tier 1 hat bewusst keinen)."""

    primary: str
    fallback: str


TASK_TO_MODEL: dict[TaskType, ModelRoute] = {
    TaskType.DEAL_EXTRACTION: {
        "primary": "anthropic/claude-sonnet-4.5",
        "fallback": "google/gemini-2.5-pro",
    },
    TaskType.CHAT_PROPOSAL: {
        "primary": "anthropic/claude-sonnet-4.5",
        "fallback": "anthropic/claude-haiku-4.5",
    },
    TaskType.CHAT_QUERY: {
        "primary": "anthropic/claude-haiku-4.5",
        "fallback": "google/gemini-2.5-flash",
    },
    TaskType.EVENT_NORMALIZE: {
        "primary": "anthropic/claude-haiku-4.5",
    },
    TaskType.ALERT_REASONING: {
        "primary": "anthropic/claude-sonnet-4.5",
    },
    TaskType.BULK_SUMMARIZE: {
        "primary": "google/gemini-2.5-flash",
    },
    TaskType.OCR_ASSIST: {
        "primary": "google/gemini-2.5-pro",
    },
}


def get_route(task_type: TaskType) -> ModelRoute:
    """Gibt den Routing-Eintrag für einen Task zurück (primary + ggf. fallback)."""
    return TASK_TO_MODEL[task_type]
