"""Tests für die Cost-Tabelle und `calc_cost`."""
from __future__ import annotations

import pytest

from app.services.llm.cost import MODEL_PRICING, calc_cost


def test_sonnet_cost_per_million_tokens() -> None:
    # 1M input + 1M output = 3.0 + 15.0 = 18.0 USD
    cost = calc_cost("anthropic/claude-sonnet-4.5", 1_000_000, 1_000_000)
    assert cost == pytest.approx(18.0)


def test_haiku_cost_small_call() -> None:
    # 10k input + 2k output -> 10_000/1_000_000 * 1.0 + 2_000/1_000_000 * 5.0
    cost = calc_cost("anthropic/claude-haiku-4.5", 10_000, 2_000)
    assert cost == pytest.approx(0.01 + 0.01)


def test_flash_is_cheapest_per_million() -> None:
    sonnet = calc_cost("anthropic/claude-sonnet-4.5", 1_000_000, 0)
    flash = calc_cost("google/gemini-2.5-flash", 1_000_000, 0)
    assert flash < sonnet


def test_unknown_model_returns_zero() -> None:
    # Gateway loggt zusätzlich eine Warning (hier nicht getestet).
    assert calc_cost("openai/gpt-10", 1000, 1000) == 0.0


def test_zero_tokens_returns_zero() -> None:
    assert calc_cost("anthropic/claude-sonnet-4.5", 0, 0) == 0.0


def test_negative_tokens_raises() -> None:
    with pytest.raises(ValueError):
        calc_cost("anthropic/claude-sonnet-4.5", -1, 0)


def test_all_routed_models_are_priced() -> None:
    from app.services.llm.router import TASK_TO_MODEL

    models: set[str] = set()
    for route in TASK_TO_MODEL.values():
        models.add(route["primary"])
        if "fallback" in route:
            models.add(route["fallback"])

    for model in models:
        assert model in MODEL_PRICING, f"Model '{model}' missing in MODEL_PRICING."
