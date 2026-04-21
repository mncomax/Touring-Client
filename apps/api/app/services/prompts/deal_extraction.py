"""System-Prompt und JSON-Schema für die Deal-Extraction-Pipeline.

Der System-Prompt wird von `ExtractionService` unverändert an den LLM-Gateway
übergeben. NIEMALS inline in Service-Code schreiben.

Schema-Konvention: Jedes extrahierbare Feld wird als Objekt mit
`value`, `confidence` (0–1) und `source_snippet` (wörtliches Zitat) geliefert.
Das LLM soll nur Felder zurückgeben, die es tatsächlich im Dokument gefunden hat —
fehlende Felder werden einfach weggelassen.
"""
from __future__ import annotations

from typing import Any


def _field_entry(value_schema: dict[str, Any]) -> dict[str, Any]:
    """Erzeugt ein JSON-Schema-Objekt für ein extrahierbares Feld.

    Jedes Feld hat `value` (typisiert), `confidence` (0.0–1.0) und
    optionalen `source_snippet` (wörtliches Zitat aus dem Original-Text).
    """
    return {
        "type": "object",
        "properties": {
            "value": value_schema,
            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
            "source_snippet": {"type": "string"},
        },
        "required": ["value", "confidence"],
        "additionalProperties": False,
    }


DEAL_EXTRACTION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "venue_name": _field_entry({"type": "string"}),
        "city": _field_entry({"type": "string"}),
        "capacity": _field_entry({"type": "integer", "minimum": 0}),
        # Raummiete in EUR
        "fee_eur": _field_entry({"type": "number", "minimum": 0}),
        # Deal-Typ: Garantie, Tür-Deal, Versus-Deal oder Co-Produktion
        "deal_type": _field_entry(
            {"type": "string", "enum": ["guarantee", "door_deal", "vs", "copro"]}
        ),
        # Artist-Anteil beim Tür-Deal (0–100)
        "door_split_artist_pct": _field_entry(
            {"type": "number", "minimum": 0, "maximum": 100}
        ),
        # GEMA-Satz in Prozent
        "gema_rate": _field_entry({"type": "number", "minimum": 0}),
        # Sperrstunde HH:MM
        "curfew_time": _field_entry(
            {"type": "string", "pattern": r"^([01]\d|2[0-3]):[0-5]\d$"}
        ),
        # Load-In-Zeit HH:MM
        "load_in_time": _field_entry(
            {"type": "string", "pattern": r"^([01]\d|2[0-3]):[0-5]\d$"}
        ),
        # Soundcheck-Zeit HH:MM
        "soundcheck_time": _field_entry(
            {"type": "string", "pattern": r"^([01]\d|2[0-3]):[0-5]\d$"}
        ),
        "catering_included": _field_entry({"type": "boolean"}),
        "hotel_included": _field_entry({"type": "boolean"}),
        "parking_available": _field_entry({"type": "boolean"}),
        # Besondere Vertragsbedingungen (Freitext)
        "special_conditions": _field_entry({"type": "string"}),
    },
    "additionalProperties": False,
}

DEAL_EXTRACTION_SYSTEM_PROMPT: str = """Du bist ein Experte für Veranstaltungsverträge und Tour-Deals im deutschsprachigen Raum (DACH).

AUFGABE:
Extrahiere alle relevanten Deal-Parameter aus dem übergebenen Vertragstext (Mietvertrag, Angebot, Offer Sheet o.Ä.).

REGELN:
1. Gib NUR Daten zurück, die explizit im Text stehen — keine Schätzungen oder Annahmen.
2. Lass Felder weg, die im Text nicht eindeutig erkennbar sind. Gib niemals "null", "unknown" oder leere Strings zurück.
3. Gib für jedes extrahierte Feld einen source_snippet zurück — ein wörtliches, möglichst kurzes Zitat aus dem Originaltext, das den extrahierten Wert belegt.
4. Setze confidence < 0.7 wenn der Wert im Text mehrdeutig, indirekt oder nur sinngemäß erkennbar ist.
5. Setze confidence >= 0.9 nur wenn der Wert explizit und eindeutig im Text steht.
6. Zahlen OHNE Tausender-Trennzeichen (12000 statt 12.000 oder 12,000).
7. Zeiten immer im Format HH:MM (24h), z. B. "23:00" oder "16:30".
8. Deal-Typen: "guarantee" = Festgage, "door_deal" = reiner Tür-Deal, "vs" = Garantie vs. Tür-Deal, "copro" = Co-Produktion/Risikoteilung.

AUSGABEFORMAT:
JSON gemäß dem vorgegebenen Schema. Nur Felder zurückgeben, die tatsächlich gefunden wurden.

BEISPIEL:
Input: "Raummiete: 2.500 € netto zzgl. MwSt. Einlass: 19:00 Uhr, Sperrstunde: 23:00 Uhr."
Output:
{
  "fee_eur": {"value": 2500, "confidence": 0.95, "source_snippet": "Raummiete: 2.500 € netto"},
  "curfew_time": {"value": "23:00", "confidence": 0.98, "source_snippet": "Sperrstunde: 23:00 Uhr"}
}"""
