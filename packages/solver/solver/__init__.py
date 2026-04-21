"""
Touring VRPTW Solver mit EU 561/2006-Constraints.

Öffentliche API:
    run_solver()       — Haupt-Einstiegspunkt (SolverAdapter)
    VRPSolver          — OR-Tools CP-SAT Solver-Implementierung
    ConstraintChecker  — EU 561/2006 Validierungslogik
    EU561Limits        — Gesetzliche Grenzwerte (unveränderlich)
    SolverConfig       — Solver-Konfiguration
    SolverResult       — Solver-Ergebnis
    SolverVenue        — Venue-Datenmodell
    SolverShow         — Show-Datenmodell
"""

__version__ = "0.1.0"

from .adapter import run_solver
from .constraint_checker import ConstraintChecker
from .eu_constraints import EU561Limits
from .models import (
    RadiusClause,
    SolverConfig,
    SolverResult,
    SolverShow,
    SolverVenue,
)
from .vrp_solver import VRPSolver

__all__ = [
    "run_solver",
    "VRPSolver",
    "ConstraintChecker",
    "EU561Limits",
    "SolverConfig",
    "SolverResult",
    "SolverShow",
    "SolverVenue",
    "RadiusClause",
]
