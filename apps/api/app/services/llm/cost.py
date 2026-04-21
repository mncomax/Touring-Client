"""Cost-Berechnung für LLM-Calls.

Preise in USD pro 1 Mio. Tokens (input / output).
Quelle: https://openrouter.ai/models (Stand April 2026, siehe LLM_STRATEGY.md).

Die Preise sind konservativ gepflegt; falls OpenRouter die Preise anpasst,
sollte die Tabelle hier aktualisiert werden. Unbekannte Modelle liefern
Kosten von 0.0 zurück (mit Warn-Log im Gateway).
"""
from __future__ import annotations

from typing import TypedDict


class ModelPricing(TypedDict):
    input: float  # USD per 1M input tokens
    output: float  # USD per 1M output tokens


MODEL_PRICING: dict[str, ModelPricing] = {
    "anthropic/claude-sonnet-4.5": {"input": 3.00, "output": 15.00},
    "anthropic/claude-haiku-4.5": {"input": 1.00, "output": 5.00},
    "google/gemini-2.5-pro": {"input": 1.25, "output": 10.00},
    "google/gemini-2.5-flash": {"input": 0.30, "output": 2.50},
}


def calc_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Berechnet Kosten eines Calls in USD.

    Unbekannte Modelle -> 0.0 (Gateway loggt das als Warning, damit
    Tabelle gepflegt werden kann).
    """
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Token counts must be non-negative.")

    pricing = MODEL_PRICING.get(model)
    if pricing is None:
        return 0.0

    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    return input_cost + output_cost
