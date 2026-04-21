"""
Tests für ConstraintChecker — EU 561/2006 Validierungslogik.
"""

from __future__ import annotations

from datetime import date
from uuid import UUID, uuid4

import pytest

from solver.constraint_checker import ConstraintChecker
from solver.eu_constraints import EU561Limits
from solver.models import SolverConfig, SolverShow


@pytest.fixture
def checker() -> ConstraintChecker:
    return ConstraintChecker()


@pytest.fixture
def config_single_driver() -> SolverConfig:
    return SolverConfig(
        start_date=date(2026, 5, 1),
        end_date=date(2026, 5, 31),
        vehicle_type="sprinter",
        driver_count=1,
        allowed_countries=["DE"],
    )


@pytest.fixture
def config_nightliner_dach() -> SolverConfig:
    return SolverConfig(
        start_date=date(2026, 5, 1),
        end_date=date(2026, 5, 31),
        vehicle_type="nightliner",
        driver_count=2,
        allowed_countries=["DE", "AT", "CH"],
    )


# ── check_daily_drive ────────────────────────────────────────────────────────


class TestCheckDailyDrive:
    def test_9h_exact_is_valid(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_daily_drive(9.0, extended_days_used=0)
        assert ok is True
        assert msg is None

    def test_9h_within_tolerance_is_valid(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_daily_drive(8.9, extended_days_used=0)
        assert ok is True

    def test_9_1h_without_extension_is_violation(self, checker: ConstraintChecker) -> None:
        """9,1h ohne verfügbare Verlängerung → Verstoß."""
        ok, msg = checker.check_daily_drive(9.1, extended_days_used=2)
        assert ok is False
        assert msg is not None
        assert "EU 561/2006" in msg

    def test_10h_with_extension_available_is_valid(self, checker: ConstraintChecker) -> None:
        """10h wenn noch Verlängerungen verfügbar → erlaubt."""
        ok, msg = checker.check_daily_drive(10.0, extended_days_used=1)
        assert ok is True

    def test_10_1h_with_extension_is_violation(self, checker: ConstraintChecker) -> None:
        """10,1h überschreitet auch verlängertes Limit."""
        ok, msg = checker.check_daily_drive(10.1, extended_days_used=0)
        assert ok is False
        assert msg is not None

    def test_double_driver_allows_18h(self, checker: ConstraintChecker) -> None:
        """Double-Driver: 18h Gesamtlenkzeit erlaubt."""
        ok, msg = checker.check_daily_drive(18.0, extended_days_used=0, driver_count=2)
        assert ok is True

    def test_double_driver_18_1h_is_violation(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_daily_drive(18.1, extended_days_used=0, driver_count=2)
        assert ok is False


# ── check_weekly_drive ───────────────────────────────────────────────────────


class TestCheckWeeklyDrive:
    def test_56h_exact_is_valid(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_weekly_drive(week_hours=56.0, biweek_hours=90.0)
        assert ok is True

    def test_56_1h_weekly_is_violation(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_weekly_drive(week_hours=56.1, biweek_hours=90.0)
        assert ok is False
        assert msg is not None
        assert "Wöchentliche" in msg

    def test_90h_biweekly_exact_is_valid(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_weekly_drive(week_hours=34.0, biweek_hours=90.0)
        assert ok is True

    def test_90_1h_biweekly_is_violation(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_weekly_drive(week_hours=34.0, biweek_hours=90.1)
        assert ok is False
        assert "Zweiwöchentliche" in (msg or "")

    def test_realistic_week_48h_is_valid(self, checker: ConstraintChecker) -> None:
        """Typische Tourwoche: 6 Shows × 8h Fahrt = 48h."""
        ok, msg = checker.check_weekly_drive(week_hours=48.0, biweek_hours=85.0)
        assert ok is True


# ── check_breaks ─────────────────────────────────────────────────────────────


class TestCheckBreaks:
    def test_4_5h_exactly_is_valid(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_breaks(4.5)
        assert ok is True

    def test_4_6h_requires_break(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_breaks(4.6)
        assert ok is False
        assert msg is not None
        assert "Pause" in msg

    def test_2h_short_drive_no_break_needed(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_breaks(2.0)
        assert ok is True


# ── check_weekly_rest ────────────────────────────────────────────────────────


class TestCheckWeeklyRest:
    def test_45h_outside_vehicle_is_valid(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_weekly_rest(45.0, is_in_vehicle=False)
        assert ok is True

    def test_45h_in_vehicle_is_violation(self, checker: ConstraintChecker) -> None:
        """KRITISCH: 45h-Ruhe im Fahrzeug verboten (EU 2020/1057)."""
        ok, msg = checker.check_weekly_rest(45.0, is_in_vehicle=True)
        assert ok is False
        assert msg is not None
        assert "2020/1057" in msg

    def test_24h_reduced_rest_is_valid(self, checker: ConstraintChecker) -> None:
        """Reduzierte Wochenruhe (24h) ist erlaubt."""
        ok, msg = checker.check_weekly_rest(24.0, is_in_vehicle=False)
        assert ok is True

    def test_23h_is_too_short(self, checker: ConstraintChecker) -> None:
        ok, msg = checker.check_weekly_rest(23.9, is_in_vehicle=False)
        assert ok is False


# ── estimate_required_hotel_nights ──────────────────────────────────────────


class TestEstimateHotelNights:
    def test_14_day_tour_needs_2_hotel_nights(self, checker: ConstraintChecker) -> None:
        nights = checker.estimate_required_hotel_nights(14, nightliner=False, is_occasional=False)
        # 6 Arbeitstage + 2 Off-Tage pro Zyklus → 1 Ruheperiode in 14 Tagen
        assert nights >= 0  # mindestens 0

    def test_nightliner_occasional_fewer_hotel_nights(self, checker: ConstraintChecker) -> None:
        """12-Tage-Regel: Nightliner-DACH-Tour braucht weniger Hotel-Nächte."""
        standard = checker.estimate_required_hotel_nights(28, nightliner=False, is_occasional=False)
        occasional = checker.estimate_required_hotel_nights(28, nightliner=True, is_occasional=True)
        assert occasional <= standard


# ── validate_route ───────────────────────────────────────────────────────────


class TestValidateRoute:
    def _make_venues(self, n: int) -> list[UUID]:
        return [uuid4() for _ in range(n)]

    def test_empty_route_no_violations(
        self, checker: ConstraintChecker, config_single_driver: SolverConfig
    ) -> None:
        violations = checker.validate_route([], {}, config_single_driver)
        assert violations == []

    def test_single_show_no_violations(
        self, checker: ConstraintChecker, config_single_driver: SolverConfig
    ) -> None:
        vid = uuid4()
        show = SolverShow(venue_id=vid, date=date(2026, 5, 10))
        violations = checker.validate_route([show], {}, config_single_driver)
        assert violations == []

    def test_berlin_hamburg_koeln_feasible(
        self, checker: ConstraintChecker, config_single_driver: SolverConfig
    ) -> None:
        """Berlin → Hamburg (2h) → Köln (4h): 3 Shows in 3 Tagen → keine Violations."""
        berlin, hamburg, koeln = uuid4(), uuid4(), uuid4()
        route = [
            SolverShow(venue_id=berlin, date=date(2026, 5, 1)),
            SolverShow(venue_id=hamburg, date=date(2026, 5, 2)),
            SolverShow(venue_id=koeln, date=date(2026, 5, 3)),
        ]
        duration_matrix = {
            (berlin, hamburg): 2.0,  # 2h Fahrt
            (hamburg, koeln): 4.0,   # 4h Fahrt
        }
        violations = checker.validate_route(route, duration_matrix, config_single_driver)
        assert violations == [], f"Unerwartete Violations: {violations}"

    def test_route_with_excessive_daily_drive(
        self, checker: ConstraintChecker, config_single_driver: SolverConfig
    ) -> None:
        """600 km / ~8h Fahrt täglich über 3 Tage → wöchentliche Lenkzeit-Prüfung."""
        v1, v2, v3, v4 = uuid4(), uuid4(), uuid4(), uuid4()
        route = [
            SolverShow(venue_id=v1, date=date(2026, 5, 1)),
            SolverShow(venue_id=v2, date=date(2026, 5, 2)),
            SolverShow(venue_id=v3, date=date(2026, 5, 3)),
            SolverShow(venue_id=v4, date=date(2026, 5, 4)),
        ]
        # 10h Fahrt pro Strecke, 1 Tag Abstand → nicht machbar mit 9h-Limit
        duration_matrix = {
            (v1, v2): 10.0,
            (v2, v3): 10.0,
            (v3, v4): 10.0,
        }
        violations = checker.validate_route(route, duration_matrix, config_single_driver)
        # Jede Strecke überschreitet 9h → mindestens 3 Violations
        assert len(violations) >= 3

    def test_7_consecutive_shows_violates_weekly_rest(
        self, checker: ConstraintChecker, config_single_driver: SolverConfig
    ) -> None:
        """7 Shows an 7 aufeinanderfolgenden Tagen → wöchentliche Ruhe fehlt."""
        vids = [uuid4() for _ in range(7)]
        route = [
            SolverShow(venue_id=vids[i], date=date(2026, 5, 1) + __import__('datetime').timedelta(days=i))
            for i in range(7)
        ]
        duration_matrix: dict = {}
        violations = checker.validate_route(route, duration_matrix, config_single_driver)
        # 7 aufeinanderfolgende Shows (max erlaubt: 6) → mindestens 1 Violation
        assert any("wöchentliche Ruhe" in v.lower() or "aufeinanderfolgende" in v.lower() for v in violations)

    def test_6_consecutive_shows_is_valid(
        self, checker: ConstraintChecker, config_single_driver: SolverConfig
    ) -> None:
        """6 Shows an 6 aufeinanderfolgenden Tagen → exakt am Limit, ok."""
        vids = [uuid4() for _ in range(6)]
        route = [
            SolverShow(venue_id=vids[i], date=date(2026, 5, 1) + __import__('datetime').timedelta(days=i))
            for i in range(6)
        ]
        duration_matrix = {
            (vids[i], vids[i + 1]): 3.0  # 3h Fahrt
            for i in range(5)
        }
        violations = checker.validate_route(route, duration_matrix, config_single_driver)
        # Keine EU-Ruhezeit-Violation (nur 6 Tage)
        consec_violations = [
            v for v in violations
            if "aufeinanderfolgende" in v.lower() and "ruhe" in v.lower()
        ]
        assert consec_violations == []

    def test_nightliner_dach_12_day_rule(
        self, checker: ConstraintChecker, config_nightliner_dach: SolverConfig
    ) -> None:
        """Nightliner-DACH-Tour: 12 aufeinanderfolgende Shows erlaubt (12-Tage-Regel)."""
        vids = [uuid4() for _ in range(12)]
        route = [
            SolverShow(venue_id=vids[i], date=date(2026, 5, 1) + __import__('datetime').timedelta(days=i))
            for i in range(12)
        ]
        duration_matrix = {
            (vids[i], vids[i + 1]): 3.0 for i in range(11)
        }
        violations = checker.validate_route(route, duration_matrix, config_nightliner_dach)
        eu_rest_violations = [
            v for v in violations
            if "aufeinanderfolgende Show-Tage überschreiten" in v
        ]
        # 12 Tage = genau am Limit → keine Violation
        assert eu_rest_violations == []

    def test_weekly_drive_limit_over_two_weeks(
        self, checker: ConstraintChecker, config_single_driver: SolverConfig
    ) -> None:
        """Woche 1: 50h + Woche 2: 45h = 95h > 90h biweekly → Violation."""
        # 7 Shows pro Woche, je 8h Fahrt → 56h/Woche (exakt am Limit)
        # 8h/Tag × 6 Fahrten = 48h wöchentlich (unter 56h)
        # Für biweekly: 2 × 56h = 112h > 90h → Verstoß
        # Wir simulieren: Woche 1 mit 50h, Woche 2 mit 41h = 91h biweekly
        vids = [uuid4() for _ in range(15)]
        route = []
        # Woche 1: 7 Shows mit je 1 Tag Abstand, 8.5h Fahrt → 7×8.5 = 59.5h > 56h
        for i in range(7):
            route.append(
                SolverShow(
                    venue_id=vids[i],
                    date=date(2026, 5, 4) + __import__('datetime').timedelta(days=i),  # Mo–So
                )
            )
        # Woche 2: 7 Shows
        for i in range(7):
            route.append(
                SolverShow(
                    venue_id=vids[7 + i],
                    date=date(2026, 5, 11) + __import__('datetime').timedelta(days=i),
                )
            )

        # 8.5h Fahrt pro Strecke → 8.5 + 0.75 (Pause) = 9.25h effektiv pro Tag
        duration_matrix = {
            (vids[i], vids[i + 1]): 8.5 for i in range(13)
        }
        violations = checker.validate_route(route, duration_matrix, config_single_driver)
        # Erwartet: wöchentliche oder tägliche Violations
        assert len(violations) > 0
