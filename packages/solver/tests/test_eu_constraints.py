"""
Tests für EU561Limits-Werte und deren Konsistenz.

Die Werte sind gesetzlich fixiert (EU-Verordnung 561/2006 + EU 2024/1006).
Diese Tests dokumentieren und verifizieren die Rechtslage.
"""

import pytest

from solver.eu_constraints import EU561Limits


@pytest.fixture
def limits() -> EU561Limits:
    return EU561Limits()


# ── Tägliche Lenkzeit ────────────────────────────────────────────────────────


class TestDailyDriveLimits:
    def test_standard_limit_is_9h(self, limits: EU561Limits) -> None:
        assert limits.daily_drive_hours == 9.0

    def test_extended_limit_is_10h(self, limits: EU561Limits) -> None:
        assert limits.daily_drive_hours_extended == 10.0

    def test_extended_allowed_2x_per_week(self, limits: EU561Limits) -> None:
        assert limits.extended_drive_days_per_week == 2

    def test_double_driver_doubles_limit(self, limits: EU561Limits) -> None:
        assert limits.max_daily_drive(driver_count=2) == 18.0  # 9h × 2

    def test_single_driver_standard_limit(self, limits: EU561Limits) -> None:
        assert limits.max_daily_drive(driver_count=1) == 9.0

    def test_three_drivers_same_as_double(self, limits: EU561Limits) -> None:
        # Nur Zwei-Fahrer-Bonus, mehr macht physisch keinen Sinn
        assert limits.max_daily_drive(driver_count=3) == 18.0


# ── Pausen ───────────────────────────────────────────────────────────────────


class TestBreakRules:
    def test_break_required_after_4_5h(self, limits: EU561Limits) -> None:
        assert limits.break_after_hours == 4.5

    def test_break_duration_is_45min(self, limits: EU561Limits) -> None:
        assert limits.break_duration_min == 45


# ── Wöchentliche Lenkzeit ────────────────────────────────────────────────────


class TestWeeklyDriveLimits:
    def test_weekly_limit_is_56h(self, limits: EU561Limits) -> None:
        assert limits.weekly_drive_hours == 56.0

    def test_biweekly_limit_is_90h(self, limits: EU561Limits) -> None:
        assert limits.biweekly_drive_hours == 90.0

    def test_two_max_weeks_do_not_exceed_biweekly(self, limits: EU561Limits) -> None:
        # 2 × 56h = 112h > 90h → biweekly ist der bindende Constraint
        assert limits.weekly_drive_hours * 2 > limits.biweekly_drive_hours


# ── Ruhezeiten ───────────────────────────────────────────────────────────────


class TestRestPeriods:
    def test_daily_rest_is_11h(self, limits: EU561Limits) -> None:
        assert limits.daily_rest_hours == 11.0

    def test_reduced_daily_rest_is_9h(self, limits: EU561Limits) -> None:
        assert limits.daily_rest_hours_reduced == 9.0

    def test_reduced_rest_allowed_3x_per_week(self, limits: EU561Limits) -> None:
        assert limits.reduced_rest_days_per_week == 3

    def test_weekly_rest_is_45h(self, limits: EU561Limits) -> None:
        assert limits.weekly_rest_hours == 45.0

    def test_reduced_weekly_rest_is_24h(self, limits: EU561Limits) -> None:
        assert limits.weekly_rest_reduced == 24.0

    def test_weekly_rest_not_in_vehicle(self, limits: EU561Limits) -> None:
        """KRITISCH: EU-Richtlinie 2020/1057 — 45h-Ruhe NICHT im Fahrzeug."""
        assert limits.weekly_rest_not_in_vehicle is True


# ── 12-Tage-Regel (EU 2024/1006, Mai-2024-Update) ───────────────────────────


class TestTwelveDayRule:
    def test_twelve_day_rule_available(self, limits: EU561Limits) -> None:
        assert limits.twelve_day_rule_available is True

    def test_standard_max_days_without_rest_is_6(self, limits: EU561Limits) -> None:
        result = limits.max_days_without_weekly_rest(is_occasional_service=False)
        assert result == 6

    def test_occasional_service_allows_12_days(self, limits: EU561Limits) -> None:
        """DACH-Touren mit Grenzüberschreitung → 12-Tage-Regel (EU 2024/1006)."""
        result = limits.max_days_without_weekly_rest(is_occasional_service=True)
        assert result == 12

    def test_occasional_without_twelve_day_rule(self) -> None:
        limits_no_rule = EU561Limits(twelve_day_rule_available=False)
        result = limits_no_rule.max_days_without_weekly_rest(is_occasional_service=True)
        assert result == 6  # Fallback auf Standard wenn Regel deaktiviert


# ── Grenzwartezeiten ─────────────────────────────────────────────────────────


class TestBorderWaits:
    def test_swiss_border_wait_is_45min(self, limits: EU561Limits) -> None:
        assert limits.swiss_border_wait_min == 45

    def test_uk_border_wait_is_60min(self, limits: EU561Limits) -> None:
        assert limits.uk_border_wait_min == 60
