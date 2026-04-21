"""Pydantic-V2-Schemas für das LLM-Gateway (Requests, Responses, Confidence)."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .router import TaskType


class ChatMessage(BaseModel):
    """OpenAI-kompatible Chat-Message."""

    model_config = ConfigDict(frozen=True)

    role: Literal["system", "user", "assistant"]
    content: str


class StructuredOutputRequest(BaseModel):
    """Payload-Container für einen Gateway-Call mit optionalem JSON-Schema."""

    task_type: TaskType
    messages: list[ChatMessage]
    json_schema: dict[str, Any] | None = None
    max_tokens: int = Field(default=4096, ge=1, le=32_768)
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)


class ConfidenceFactors(BaseModel):
    """Eingabe-Faktoren für `compute_confidence` (jeweils 0.0 - 1.0).

    - schema_validity_pass: 1.0 wenn Response JSON-Schema-valide ist, sonst 0.0
    - all_required_fields: Anteil aller required-Felder, die wirklich vorhanden sind
    - source_snippets_provided: 1.0 wenn PDF-/Text-Snippets als Beleg mitgeliefert wurden
    - model_self_confidence: Vom Modell selbst angegebener Confidence-Wert
    """

    schema_validity_pass: float = Field(ge=0.0, le=1.0)
    all_required_fields: float = Field(ge=0.0, le=1.0)
    source_snippets_provided: float = Field(ge=0.0, le=1.0)
    model_self_confidence: float = Field(ge=0.0, le=1.0)


class LlmCallResult(BaseModel):
    """Ergebnis eines erfolgreichen LLM-Calls (inkl. Tracking-Metadaten)."""

    model_config = ConfigDict(populate_by_name=True)

    model_used: str
    content: str
    parsed_json: dict[str, Any] | None = None
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_usd: float = Field(ge=0.0)
    latency_ms: int = Field(ge=0)
    confidence_score: float | None = Field(default=None, ge=0.0, le=1.0)
    raw_response_id: str
