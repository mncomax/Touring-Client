"""TourParameters — strukturierte Solver-Constraints für eine Tour.

Wird als JSONB im `parameters`-Feld der `tours`-Tabelle gespeichert.
Drei-Tier-System: HARD (muss eingehalten werden), PREFERRED (Kostenstrafe),
NICE_TO_HAVE (minimale Strafe). EU 561/2006 ist immer HARD.
"""
from __future__ import annotations

from datetime import date
from enum import IntEnum
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.schemas.common import BaseSchema


class ConstraintTier(IntEnum):
    HARD = 1         # Muss eingehalten werden — Route bricht bei Verletzung ab
    PREFERRED = 2    # Soll eingehalten werden — Kostenstrafe im Solver
    NICE_TO_HAVE = 3 # Wünschenswert — minimale Kostenstrafe


class TourParameters(BaseSchema):
    """Vollständige Solver-Parameter einer Tour.

    Serialisierbar als JSON für die Postgres-JSONB-Spalte `tours.parameters`.
    """

    # --- Zeitraum (wird redundant zu tours.start_date / end_date gehalten für Solver-Convenience)
    start_date: date
    end_date: date
    start_city: str | None = None
    end_city: str | None = None

    # --- Shows (tier-Annotation als Doku; Enforcement im Solver)
    mandatory_cities: list[str] = Field(
        default_factory=list,
        description="Städte, in denen gespielt WERDEN MUSS (HARD).",
    )
    shows_per_city: dict[str, int] = Field(
        default_factory=dict,
        description="Gewünschte Show-Anzahl pro Stadt (PREFERRED).",
    )
    weekend_focus: bool = Field(
        default=True,
        description="Wochenend-Shows bevorzugen (PREFERRED).",
    )

    # --- Distanz & Fahrzeit
    max_drive_km_per_day: int = Field(
        default=500,
        ge=1,
        le=2000,
        description="Max. Fahrtstrecke pro Tag in km (PREFERRED).",
    )
    # EU 561/2006 — 9h Tageslenkzeit; HARD
    max_drive_hours_per_day: float = Field(
        default=9.0,
        ge=0.5,
        le=10.0,
        description="Max. Lenkzeit pro Tag in Stunden (HARD, EU 561/2006). "
                    "Erlaubt 2×/Woche 10 h; Default 9 h ist konservativ.",
    )

    # --- Off-Days / Ruhezeiten
    max_consecutive_shows: int = Field(
        default=5,
        ge=1,
        le=14,
        description="Max. aufeinanderfolgende Show-Tage ohne Off-Day (PREFERRED).",
    )
    max_consecutive_off_days: int = Field(
        default=2,
        ge=1,
        le=7,
        description="Max. aufeinanderfolgende Off-Days (PREFERRED, Effizienz).",
    )
    off_day_cities: list[str] = Field(
        default_factory=list,
        description="Bevorzugte Städte für Off-Days / Hotel-Nights (NICE_TO_HAVE).",
    )

    # --- Fahrzeug & Crew
    vehicle_type: Literal["car", "sprinter", "nightliner"] = Field(
        default="sprinter",
        description="Transportmittel bestimmt Durchschnittsgeschwindigkeit + Kapazität.",
    )
    driver_count: int = Field(
        default=1,
        ge=1,
        le=2,
        description="Anzahl Fahrer. 2 = Double-Driver verdoppelt effektive Lenkzeit.",
    )
    crew_size: int = Field(
        default=4,
        ge=1,
        le=30,
        description="Gesamtgröße der reisenden Crew (inkl. Artist).",
    )

    # --- Constraint-Gewichte für Solver-Kostenfunktion
    constraint_weights: dict[str, float] = Field(
        default_factory=lambda: {
            "revenue": 1.0,
            "distance": 0.5,
            "weekend_focus": 0.8,
        },
        description="Gewichtungs-Map für Solver-Kosten. Schlüssel = Constraint-Name.",
    )

    # --- Geographische Einschränkungen
    allow_border_crossings: list[str] = Field(
        default_factory=lambda: ["AT", "CH"],
        description="Erlaubte Länder außer DE (ISO-3166-1-Alpha-2).",
    )

    notes: str | None = Field(
        default=None,
        max_length=2000,
        description="Freitext-Notizen für Planer (nicht Solver-relevant).",
    )

    @field_validator("end_date")
    @classmethod
    def end_after_start(cls, v: date, info: object) -> date:
        # info.data ist bei Pydantic V2 ein dict mit den bereits validierten Feldern
        data = getattr(info, "data", {})
        start = data.get("start_date")
        if start and v < start:
            raise ValueError("end_date muss >= start_date sein")
        return v

    @field_validator("constraint_weights")
    @classmethod
    def weights_positive(cls, v: dict[str, float]) -> dict[str, float]:
        for key, weight in v.items():
            if weight < 0:
                raise ValueError(
                    f"Constraint-Gewicht '{key}' muss >= 0 sein, ist {weight}"
                )
        return v

    @model_validator(mode="after")
    def validate_driver_vehicle_combo(self) -> "TourParameters":
        if self.vehicle_type == "car" and self.driver_count == 2:
            raise ValueError(
                "Double-Driver nur für Sprinter/Nightliner sinnvoll, nicht für PKW."
            )
        return self

    def effective_max_drive_hours(self) -> float:
        """Effektive Max-Lenkzeit unter Berücksichtigung von Double-Driver."""
        return self.max_drive_hours_per_day * self.driver_count
