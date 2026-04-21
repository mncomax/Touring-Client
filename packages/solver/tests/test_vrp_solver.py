"""
Tests für VRPSolver und SolverAdapter.

WICHTIG: Diese Tests verwenden echte OR-Tools-Calls.
Für CI-Performance: Kleine Szenarien (≤5 Venues, ≤30 Tage) mit timeout_s=10.
"""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID, uuid4

import pytest

from solver.adapter import run_solver
from solver.models import SolverConfig, SolverResult, SolverShow, SolverVenue
from solver.vrp_solver import VRPSolver

# ── Test-Fixtures ────────────────────────────────────────────────────────────

# Realistische DACH-Venues mit approximativen Koordinaten
BERLIN = uuid4()
HAMBURG = uuid4()
MUENCHEN = uuid4()
KOELN = uuid4()
FRANKFURT = uuid4()

TEST_VENUES = [
    SolverVenue(id=BERLIN, city="Berlin", lat=52.52, lon=13.40),
    SolverVenue(id=HAMBURG, city="Hamburg", lat=53.55, lon=10.00),
    SolverVenue(id=MUENCHEN, city="München", lat=48.14, lon=11.58),
    SolverVenue(id=KOELN, city="Köln", lat=50.94, lon=6.96),
    SolverVenue(id=FRANKFURT, city="Frankfurt", lat=50.11, lon=8.68),
]

# Fahrtzeiten in Stunden (approximativ, ohne Pause)
# Echte OSRM-Werte werden in Integration-Tests verwendet
TEST_DURATION_MATRIX: dict[tuple[UUID, UUID], float] = {
    (BERLIN, HAMBURG): 2.5,
    (BERLIN, MUENCHEN): 6.0,
    (BERLIN, KOELN): 5.5,
    (BERLIN, FRANKFURT): 4.5,
    (HAMBURG, BERLIN): 2.5,
    (HAMBURG, MUENCHEN): 7.0,
    (HAMBURG, KOELN): 4.5,
    (HAMBURG, FRANKFURT): 5.0,
    (MUENCHEN, BERLIN): 6.0,
    (MUENCHEN, HAMBURG): 7.0,
    (MUENCHEN, KOELN): 5.0,
    (MUENCHEN, FRANKFURT): 3.5,
    (KOELN, BERLIN): 5.5,
    (KOELN, HAMBURG): 4.5,
    (KOELN, MUENCHEN): 5.0,
    (KOELN, FRANKFURT): 2.0,
    (FRANKFURT, BERLIN): 4.5,
    (FRANKFURT, HAMBURG): 5.0,
    (FRANKFURT, MUENCHEN): 3.5,
    (FRANKFURT, KOELN): 2.0,
}

# Distanzen in km (approximativ)
TEST_DISTANCE_MATRIX: dict[tuple[UUID, UUID], float] = {
    (BERLIN, HAMBURG): 280,
    (BERLIN, MUENCHEN): 590,
    (BERLIN, KOELN): 570,
    (BERLIN, FRANKFURT): 550,
    (HAMBURG, BERLIN): 280,
    (HAMBURG, MUENCHEN): 780,
    (HAMBURG, KOELN): 420,
    (HAMBURG, FRANKFURT): 500,
    (MUENCHEN, BERLIN): 590,
    (MUENCHEN, HAMBURG): 780,
    (MUENCHEN, KOELN): 580,
    (MUENCHEN, FRANKFURT): 390,
    (KOELN, BERLIN): 570,
    (KOELN, HAMBURG): 420,
    (KOELN, MUENCHEN): 580,
    (KOELN, FRANKFURT): 190,
    (FRANKFURT, BERLIN): 550,
    (FRANKFURT, HAMBURG): 500,
    (FRANKFURT, MUENCHEN): 390,
    (FRANKFURT, KOELN): 190,
}


def make_config(
    start: date = date(2026, 5, 1),
    end: date = date(2026, 5, 30),
    mandatory: list[UUID] | None = None,
    vehicle: str = "sprinter",
    driver_count: int = 1,
    objective: str = "min_distance",
    countries: list[str] | None = None,
) -> SolverConfig:
    return SolverConfig(
        start_date=start,
        end_date=end,
        mandatory_venue_ids=mandatory or [],
        vehicle_type=vehicle,  # type: ignore[arg-type]
        driver_count=driver_count,
        allowed_countries=countries or ["DE"],
        objective=objective,  # type: ignore[arg-type]
    )


# ── Basis-Solver-Tests ───────────────────────────────────────────────────────


class TestVRPSolverBasic:
    def test_5_venues_3_mandatory_finds_feasible_solution(self) -> None:
        """5 Venues, 3 mandatory, 30 Tage → feasible Lösung in <10s."""
        config = make_config(
            mandatory=[BERLIN, HAMBURG, FRANKFURT],
        )
        solver = VRPSolver(
            config=config,
            venues=TEST_VENUES,
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
        )
        result = solver.solve(timeout_s=10)

        assert result.status in ("optimal", "feasible"), (
            f"Erwartete feasible Lösung, erhielt: {result.status}, "
            f"Violations: {result.violations}"
        )
        assert result.solve_time_s < 10.0

    def test_mandatory_venues_present_in_route(self) -> None:
        """Mandatory Venues müssen IMMER in der Route erscheinen."""
        config = make_config(mandatory=[BERLIN, MUENCHEN, KOELN])
        solver = VRPSolver(
            config=config,
            venues=TEST_VENUES,
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
        )
        result = solver.solve(timeout_s=10)

        assert result.status in ("optimal", "feasible")
        route_venue_ids = {show.venue_id for show in result.route}

        for mandatory_id in [BERLIN, MUENCHEN, KOELN]:
            assert mandatory_id in route_venue_ids, (
                f"Mandatory Venue {mandatory_id} fehlt in der Route!"
            )

    def test_route_shows_have_valid_dates(self) -> None:
        """Alle Shows in der Route müssen ein Datum innerhalb des Tour-Zeitraums haben."""
        config = make_config(mandatory=[BERLIN, FRANKFURT])
        solver = VRPSolver(
            config=config,
            venues=TEST_VENUES[:3],
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
        )
        result = solver.solve(timeout_s=10)

        assert result.status in ("optimal", "feasible")
        for show in result.route:
            assert show.date is not None, "Show hat kein Datum"
            assert config.start_date <= show.date <= config.end_date, (
                f"Show-Datum {show.date} außerhalb des Tour-Zeitraums"
            )

    def test_no_duplicate_dates_in_route(self) -> None:
        """Keine zwei Shows am gleichen Tag."""
        config = make_config(mandatory=[BERLIN, HAMBURG, FRANKFURT])
        solver = VRPSolver(
            config=config,
            venues=TEST_VENUES,
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
        )
        result = solver.solve(timeout_s=10)

        assert result.status in ("optimal", "feasible")
        dates = [s.date for s in result.route if s.date is not None]
        assert len(dates) == len(set(dates)), "Doppelte Show-Termine in Route!"


# ── Infeasibility-Tests ──────────────────────────────────────────────────────


class TestInfeasibility:
    def test_mandatory_venues_exceed_tour_window(self) -> None:
        """
        5 mandatory Venues mit je 6h Fahrt, Tour-Zeitraum nur 3 Tage
        → infeasible (min. 5 Tage benötigt).
        """
        config = SolverConfig(
            start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 3),  # Nur 3 Tage
            mandatory_venue_ids=[BERLIN, HAMBURG, MUENCHEN, KOELN, FRANKFURT],
            vehicle_type="sprinter",
            driver_count=1,
            allowed_countries=["DE"],
            objective="min_distance",
        )
        solver = VRPSolver(
            config=config,
            venues=TEST_VENUES,
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
        )
        result = solver.solve(timeout_s=10)

        assert result.status == "infeasible", (
            f"Erwartete infeasible, erhielt: {result.status} mit Route: {result.route}"
        )
        assert len(result.violations) > 0

    def test_empty_venues_returns_infeasible(self) -> None:
        config = make_config()
        solver = VRPSolver(
            config=config,
            venues=[],
            fixed_shows=[],
            distance_matrix={},
            duration_matrix={},
        )
        result = solver.solve(timeout_s=5)
        assert result.status == "infeasible"

    def test_invalid_date_range_returns_infeasible(self) -> None:
        config = SolverConfig(
            start_date=date(2026, 5, 10),
            end_date=date(2026, 5, 9),  # end < start
            vehicle_type="car",
            driver_count=1,
            allowed_countries=["DE"],
            objective="min_distance",
        )
        solver = VRPSolver(
            config=config,
            venues=TEST_VENUES[:2],
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
        )
        result = solver.solve(timeout_s=5)
        assert result.status == "infeasible"


# ── Fixed Shows ──────────────────────────────────────────────────────────────


class TestFixedShows:
    def test_fixed_show_appears_on_correct_date(self) -> None:
        """Fixed Show muss genau am vorgegebenen Datum im Ergebnis erscheinen."""
        fixed_date = date(2026, 5, 15)
        fixed_show = SolverShow(
            venue_id=BERLIN,
            date=fixed_date,
            is_fixed=True,
            fee_eur=2500.0,
        )
        config = make_config(mandatory=[BERLIN])
        solver = VRPSolver(
            config=config,
            venues=TEST_VENUES,
            fixed_shows=[fixed_show],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
        )
        result = solver.solve(timeout_s=10)

        assert result.status in ("optimal", "feasible")
        berlin_shows = [s for s in result.route if s.venue_id == BERLIN]
        assert len(berlin_shows) == 1
        assert berlin_shows[0].date == fixed_date, (
            f"Fixed Show nicht am richtigen Datum: {berlin_shows[0].date} ≠ {fixed_date}"
        )
        assert berlin_shows[0].is_fixed is True

    def test_fixed_show_fee_preserved_in_result(self) -> None:
        """Fee aus Fixed Show wird in SolverResult übernommen."""
        fixed_show = SolverShow(
            venue_id=FRANKFURT,
            date=date(2026, 5, 10),
            is_fixed=True,
            fee_eur=3000.0,
        )
        config = make_config(mandatory=[FRANKFURT])
        solver = VRPSolver(
            config=config,
            venues=[TEST_VENUES[4]],  # nur Frankfurt
            fixed_shows=[fixed_show],
            distance_matrix={},
            duration_matrix={},
        )
        result = solver.solve(timeout_s=10)

        assert result.status in ("optimal", "feasible")
        ffm_shows = [s for s in result.route if s.venue_id == FRANKFURT]
        assert len(ffm_shows) == 1
        assert ffm_shows[0].fee_eur == 3000.0


# ── Objectives ───────────────────────────────────────────────────────────────


class TestObjectives:
    def test_min_distance_returns_result(self) -> None:
        config = make_config(mandatory=[BERLIN, FRANKFURT], objective="min_distance")
        result = run_solver(
            config=config,
            venues=TEST_VENUES,
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
            timeout_s=10,
        )
        assert result.status in ("optimal", "feasible")
        assert result.total_distance_km >= 0

    def test_max_shows_schedules_more_venues(self) -> None:
        """max_shows-Objective sollte mehr Venues einplanen als min_distance."""
        base_config_kwargs = dict(
            start=date(2026, 5, 1),
            end=date(2026, 5, 30),
            mandatory=[BERLIN],
            vehicle="sprinter",
            driver_count=1,
        )

        result_min_dist = run_solver(
            config=make_config(**base_config_kwargs, objective="min_distance"),
            venues=TEST_VENUES,
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
            timeout_s=10,
        )
        result_max_shows = run_solver(
            config=make_config(**base_config_kwargs, objective="max_shows"),
            venues=TEST_VENUES,
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
            timeout_s=10,
        )

        assert result_max_shows.status in ("optimal", "feasible")
        # max_shows sollte mindestens so viele Shows haben wie min_distance
        assert len(result_max_shows.route) >= len(result_min_dist.route)


# ── Adapter-Tests ────────────────────────────────────────────────────────────


class TestSolverAdapter:
    def test_run_solver_returns_solver_result(self) -> None:
        result = run_solver(
            config=make_config(mandatory=[BERLIN, HAMBURG]),
            venues=TEST_VENUES,
            fixed_shows=[],
            distance_matrix=TEST_DISTANCE_MATRIX,
            duration_matrix=TEST_DURATION_MATRIX,
            timeout_s=10,
        )
        assert isinstance(result, SolverResult)
        assert result.status in ("optimal", "feasible", "infeasible", "timeout")
        assert result.solve_time_s >= 0

    def test_adapter_result_is_pydantic_serializable(self) -> None:
        """SolverResult muss JSON-serialisierbar sein (für Celery-Task-Return)."""
        result = run_solver(
            config=make_config(mandatory=[BERLIN]),
            venues=[TEST_VENUES[0]],
            fixed_shows=[],
            distance_matrix={},
            duration_matrix={},
            timeout_s=10,
        )
        # model_dump() + model_validate() als Round-trip-Test
        dumped = result.model_dump()
        restored = SolverResult.model_validate(dumped)
        assert restored.status == result.status
        assert restored.total_distance_km == result.total_distance_km
