"""
SolverAdapter — Hexagonaler Adapter zwischen FastAPI/Celery und VRPSolver.

Dieser Adapter ist der EINZIGE Berührungspunkt zwischen der API-Schicht und
dem internen Solver. Ein späterer Wechsel zu Timefold o.Ä. erfordert nur
Änderungen in dieser Datei (Austausch von VRPSolver durch neuen Adapter).

Wird in Wave 2h als Celery-Task-Wrapper verwendet:
    @celery.task
    def solve_tour_route_task(payload: dict) -> dict:
        config = SolverConfig(**payload["config"])
        ...
        result = run_solver(config, venues, fixed_shows, dist_matrix, dur_matrix)
        return result.model_dump()
"""

from __future__ import annotations

from uuid import UUID

import structlog

from .models import SolverConfig, SolverResult, SolverShow, SolverVenue
from .vrp_solver import VRPSolver

logger = structlog.get_logger(__name__)


def run_solver(
    config: SolverConfig,
    venues: list[SolverVenue],
    fixed_shows: list[SolverShow],
    distance_matrix: dict[tuple[UUID, UUID], float],
    duration_matrix: dict[tuple[UUID, UUID], float],
    timeout_s: int = 60,
) -> SolverResult:
    """
    Haupt-Einstiegspunkt des VRPTW-Solvers (Hexagonal-Adapter-Funktion).

    Args:
        config:          Tour-Konfiguration (Zeitraum, Fahrzeug, Objective, ...)
        venues:          Candidate-Venues (bereits gefiltert, geocodiert)
        fixed_shows:     Bereits gebuchte Shows (Datum ist fixiert)
        distance_matrix: Distanzen in km zwischen Venue-Paaren (UUID-Tupel)
        duration_matrix: Fahrtzeiten in Stunden zwischen Venue-Paaren (UUID-Tupel)
        timeout_s:       Max. Solver-Laufzeit in Sekunden

    Returns:
        SolverResult mit Status, geordneter Route, EU-Violations und Objective-Wert.
        Das Ergebnis ist ein VORSCHLAG (ProposedChange) — der User muss bestätigen.
    """
    logger.info(
        "solver_adapter_start",
        n_venues=len(venues),
        n_fixed_shows=len(fixed_shows),
        objective=config.objective,
        vehicle_type=config.vehicle_type,
        driver_count=config.driver_count,
        timeout_s=timeout_s,
        tour_days=(config.end_date - config.start_date).days + 1,
    )

    solver = VRPSolver(
        config=config,
        venues=venues,
        fixed_shows=fixed_shows,
        distance_matrix=distance_matrix,
        duration_matrix=duration_matrix,
    )

    result = solver.solve(timeout_s=timeout_s)

    logger.info(
        "solver_adapter_done",
        status=result.status,
        n_shows=len(result.route),
        total_distance_km=round(result.total_distance_km, 1),
        total_drive_hours=round(result.total_drive_hours, 1),
        n_violations=len(result.violations),
        solve_time_s=round(result.solve_time_s, 2),
    )

    return result
