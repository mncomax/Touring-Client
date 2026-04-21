"""Datenmodelle für den VRPTW-Solver (keine DB-Abhängigkeit)."""

from __future__ import annotations

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class RadiusClause(BaseModel):
    """Vertragsklausel: Keine Show im Umkreis von radius_km für ±days."""

    radius_km: int
    days_before: int
    days_after: int


class SolverVenue(BaseModel):
    """Venue-Repräsentation für den Solver (ohne DB-spezifische Felder)."""

    id: UUID
    city: str
    lat: float
    lon: float
    capacity: int | None = None
    radius_clauses: list[RadiusClause] = Field(default_factory=list)


class SolverShow(BaseModel):
    """
    Show innerhalb einer Tour (existierend oder vorgeschlagen).
    date=None bedeutet: Datum vom Solver berechnen lassen.
    """

    id: UUID | None = None
    venue_id: UUID
    date: date | None = None
    is_fixed: bool = False  # Fest gebuchte Shows werden nicht verschoben
    fee_eur: float = 0.0
    expenses_eur: float = 0.0


class SolverConfig(BaseModel):
    """Konfiguration für einen Solver-Lauf."""

    start_date: date
    end_date: date
    mandatory_venue_ids: list[UUID] = Field(default_factory=list)
    vehicle_type: Literal["car", "sprinter", "nightliner"]
    driver_count: int = 1
    crew_size: int = 4
    max_drive_km_per_day: float = 500.0
    max_consecutive_shows: int = 5
    weekend_focus: bool = True
    start_city: str | None = None
    end_city: str | None = None
    allowed_countries: list[str] = Field(default_factory=lambda: ["DE", "AT", "CH"])
    objective: Literal["min_distance", "max_shows", "max_revenue"] = "min_distance"


class SolverResult(BaseModel):
    """Ergebnis eines Solver-Laufs."""

    status: Literal["optimal", "feasible", "infeasible", "timeout"]
    solve_time_s: float
    route: list[SolverShow]  # geordnete Route (nach Datum)
    total_distance_km: float
    total_drive_hours: float
    violations: list[str]  # EU-Constraint-Verletzungen als Warnungen
    objective_value: float
