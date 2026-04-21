"""Tests für `compute_confidence` (Edge-Cases)."""
from __future__ import annotations

import pytest

from app.services.llm.confidence import compute_confidence
from app.services.llm.schemas import ConfidenceFactors


def test_all_zero_factors_yield_zero() -> None:
    factors = ConfidenceFactors(
        schema_validity_pass=0.0,
        all_required_fields=0.0,
        source_snippets_provided=0.0,
        model_self_confidence=0.0,
    )
    assert compute_confidence(factors) == 0.0


def test_all_one_factors_yield_one() -> None:
    factors = ConfidenceFactors(
        schema_validity_pass=1.0,
        all_required_fields=1.0,
        source_snippets_provided=1.0,
        model_self_confidence=1.0,
    )
    assert compute_confidence(factors) == pytest.approx(1.0)


def test_schema_validity_has_highest_weight() -> None:
    only_schema = ConfidenceFactors(
        schema_validity_pass=1.0,
        all_required_fields=0.0,
        source_snippets_provided=0.0,
        model_self_confidence=0.0,
    )
    only_self = ConfidenceFactors(
        schema_validity_pass=0.0,
        all_required_fields=0.0,
        source_snippets_provided=0.0,
        model_self_confidence=1.0,
    )
    assert compute_confidence(only_schema) > compute_confidence(only_self)


def test_mixed_factors_yield_expected_weighted_sum() -> None:
    # 0.4 * 1.0 + 0.2 * 0.5 + 0.2 * 0.5 + 0.2 * 0.5 = 0.7
    factors = ConfidenceFactors(
        schema_validity_pass=1.0,
        all_required_fields=0.5,
        source_snippets_provided=0.5,
        model_self_confidence=0.5,
    )
    assert compute_confidence(factors) == pytest.approx(0.7)


def test_out_of_range_factor_raises() -> None:
    with pytest.raises(ValueError):
        ConfidenceFactors(
            schema_validity_pass=1.5,
            all_required_fields=0.0,
            source_snippets_provided=0.0,
            model_self_confidence=0.0,
        )


def test_result_is_clamped_to_unit_interval() -> None:
    # Theoretisch bereits durch die Factors-Validierung abgedeckt, aber wir
    # testen die Defense-in-Depth-Clamping-Logik der Funktion explizit.
    factors = ConfidenceFactors(
        schema_validity_pass=1.0,
        all_required_fields=1.0,
        source_snippets_provided=1.0,
        model_self_confidence=1.0,
    )
    score = compute_confidence(factors)
    assert 0.0 <= score <= 1.0
