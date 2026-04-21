"""Confidence-Score-Berechnung für strukturierte LLM-Outputs.

Gewichtete Kombination aus vier Faktoren (siehe `docs/LLM_STRATEGY.md`):

- schema_validity_pass      (Gewicht 0.4)  - JSON-Schema-Validierung bestanden?
- all_required_fields       (Gewicht 0.2)  - Sind alle required-Felder gefüllt?
- source_snippets_provided  (Gewicht 0.2)  - Hat das Modell PDF-Snippets als Beleg geliefert?
- model_self_confidence     (Gewicht 0.2)  - Eigenangabe des Modells (mit Vorsicht)

Summe der Gewichte: 1.0 -> Rückgabe ist garantiert im Intervall [0.0, 1.0].
"""
from __future__ import annotations

from .schemas import ConfidenceFactors

WEIGHT_SCHEMA_VALIDITY = 0.4
WEIGHT_REQUIRED_FIELDS = 0.2
WEIGHT_SOURCE_SNIPPETS = 0.2
WEIGHT_MODEL_SELF = 0.2


def compute_confidence(factors: ConfidenceFactors) -> float:
    """Kombiniert die Faktoren zu einem finalen Confidence-Score (0.0 - 1.0)."""
    score = (
        factors.schema_validity_pass * WEIGHT_SCHEMA_VALIDITY
        + factors.all_required_fields * WEIGHT_REQUIRED_FIELDS
        + factors.source_snippets_provided * WEIGHT_SOURCE_SNIPPETS
        + factors.model_self_confidence * WEIGHT_MODEL_SELF
    )
    return max(0.0, min(1.0, score))
