"""Custom exceptions für das LLM-Gateway."""
from __future__ import annotations


class LlmError(Exception):
    """Basis-Exception für alle LLM-Gateway-Fehler."""


class BudgetExceededError(LlmError):
    """Monatliches LLM-Budget wurde erreicht/überschritten."""

    def __init__(self, current_spend_usd: float, monthly_budget_usd: float) -> None:
        self.current_spend_usd = current_spend_usd
        self.monthly_budget_usd = monthly_budget_usd
        super().__init__(
            f"LLM-Budget erschöpft: {current_spend_usd:.2f} USD / "
            f"{monthly_budget_usd:.2f} USD (monatliches Limit)."
        )


class ModelUnavailableError(LlmError):
    """Primary- und Fallback-Modell sind nicht verfügbar (z.B. alle Provider down)."""

    def __init__(self, model: str, reason: str) -> None:
        self.model = model
        self.reason = reason
        super().__init__(f"Modell '{model}' nicht verfügbar: {reason}")


class StructuredOutputValidationError(LlmError):
    """Response entspricht nicht dem übergebenen JSON-Schema."""

    def __init__(self, message: str, raw_content: str | None = None) -> None:
        self.raw_content = raw_content
        super().__init__(message)
