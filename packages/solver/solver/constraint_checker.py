"""
Validierung von Touren-Routen gegen EU 561/2006.

Der ConstraintChecker wird sowohl zur Nachvalidierung von Solver-Ergebnissen
als auch unabhängig im AlertService verwendet.
"""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from .eu_constraints import EU561Limits
from .models import SolverConfig, SolverShow


class ConstraintChecker:
    def __init__(self, limits: EU561Limits | None = None) -> None:
        self.limits = limits or EU561Limits()

    # ── Einzelne Constraint-Checks ────────────────────────────────────────────

    def check_daily_drive(
        self,
        drive_hours: float,
        extended_days_used: int,
        driver_count: int = 1,
    ) -> tuple[bool, str | None]:
        """
        Prüft tägliche Lenkzeit (EU 561/2006 Art. 6).
        extended_days_used: wie viele Verlängerungen bereits diese Woche genutzt.
        """
        if driver_count >= 2:
            max_h = self.limits.daily_drive_hours * self.limits.double_driver_daily_multiplier
        elif extended_days_used < self.limits.extended_drive_days_per_week:
            max_h = self.limits.daily_drive_hours_extended
        else:
            max_h = self.limits.daily_drive_hours

        if drive_hours > max_h:
            return (
                False,
                (
                    f"Tägliche Lenkzeit überschritten: {drive_hours:.1f}h > {max_h:.1f}h"
                    f" (EU 561/2006 Art. 6)"
                ),
            )
        return True, None

    def check_weekly_drive(
        self,
        week_hours: float,
        biweek_hours: float,
    ) -> tuple[bool, str | None]:
        """
        Prüft wöchentliche und zweiwöchentliche Lenkzeit (EU 561/2006 Art. 6 Abs. 2–3).
        biweek_hours: Summe aktueller + vorheriger Woche.
        """
        if week_hours > self.limits.weekly_drive_hours:
            return (
                False,
                (
                    f"Wöchentliche Lenkzeit überschritten:"
                    f" {week_hours:.1f}h > {self.limits.weekly_drive_hours:.1f}h"
                    f" (EU 561/2006 Art. 6 Abs. 2)"
                ),
            )
        if biweek_hours > self.limits.biweekly_drive_hours:
            return (
                False,
                (
                    f"Zweiwöchentliche Lenkzeit überschritten:"
                    f" {biweek_hours:.1f}h > {self.limits.biweekly_drive_hours:.1f}h"
                    f" (EU 561/2006 Art. 6 Abs. 3)"
                ),
            )
        return True, None

    def check_breaks(self, drive_session_hours: float) -> tuple[bool, str | None]:
        """
        Prüft ob nach 4,5h Fahrt eine 45-min-Pause erfolgt (EU 561/2006 Art. 7).
        drive_session_hours: Fahrtdauer OHNE Pausen.
        """
        if drive_session_hours > self.limits.break_after_hours:
            return (
                False,
                (
                    f"Pause erforderlich: {drive_session_hours:.1f}h Fahrt ohne"
                    f" {self.limits.break_duration_min} min Pause"
                    f" (EU 561/2006 Art. 7, max. {self.limits.break_after_hours}h)"
                ),
            )
        return True, None

    def check_weekly_rest(
        self,
        last_rest_hours: float,
        is_in_vehicle: bool,
        vehicle_type: str = "car",
    ) -> tuple[bool, str | None]:
        """
        Prüft wöchentliche Ruhezeit (EU 561/2006 Art. 8 + EU 2020/1057).
        KRITISCH: 45h-Ruhe darf NICHT im Fahrzeug stattfinden!
        """
        if last_rest_hours < self.limits.weekly_rest_reduced:
            return (
                False,
                (
                    f"Wöchentliche Ruhezeit zu kurz:"
                    f" {last_rest_hours:.1f}h < {self.limits.weekly_rest_reduced:.1f}h"
                    f" (EU 561/2006 Art. 8 Abs. 6)"
                ),
            )
        # Volle wöchentliche Ruhe (45h) darf nicht im Fahrzeug verbracht werden
        if last_rest_hours >= self.limits.weekly_rest_hours and is_in_vehicle:
            return (
                False,
                (
                    f"Wöchentliche 45h-Ruhe darf NICHT im Fahrzeug verbracht werden"
                    f" (EU-Richtlinie 2020/1057) — Hotel obligatorisch"
                ),
            )
        return True, None

    def estimate_required_hotel_nights(
        self,
        tour_days: int,
        nightliner: bool = False,
        is_occasional: bool = True,
    ) -> int:
        """
        Schätzt Mindestanzahl Hotel-Nächte für wöchentliche Ruhepausen.
        Pro Ruheperiode: 2 Nächte (45h = ~2 Übernachtungen).
        """
        # 12-Tage-Regel für DACH-Touren (Occasional Services)
        max_work_days = self.limits.max_days_without_weekly_rest(
            is_occasional_service=nightliner and is_occasional
        )
        # Anzahl Ruhepausen: Tour-Tage / (Arbeitstage + 2 Off-Tage) abgerundet
        rest_periods = tour_days // (max_work_days + 2)
        return rest_periods * 2  # 2 Nächte pro Wochenruhe

    # ── Vollständige Routen-Validierung ──────────────────────────────────────

    def validate_route(
        self,
        route: list[SolverShow],
        duration_matrix: dict[tuple[UUID, UUID], float],
        config: SolverConfig,
    ) -> list[str]:
        """
        Vollständige Routen-Validierung gegen EU 561/2006.
        Gibt Liste aller Constraint-Verletzungen zurück (leer = konform).

        duration_matrix: Fahrtdauer in Stunden zwischen Venue-Paaren (UUID-Tupel).
        """
        violations: list[str] = []

        scheduled = [s for s in route if s.date is not None]
        if len(scheduled) < 2:
            return violations

        sorted_route = sorted(scheduled, key=lambda s: s.date)  # type: ignore[arg-type]

        # Berechne effektive Fahrtzeiten (inkl. Pflichtpausen)
        daily_drive: dict[date, float] = {}

        for i in range(1, len(sorted_route)):
            prev = sorted_route[i - 1]
            curr = sorted_route[i]
            assert prev.date is not None and curr.date is not None

            days_gap = (curr.date - prev.date).days
            if days_gap <= 0:
                violations.append(
                    f"Ungültige Reihenfolge: Shows am selben Tag oder rückwärts"
                    f" ({prev.venue_id} → {curr.venue_id})"
                )
                continue

            raw_hours = duration_matrix.get((prev.venue_id, curr.venue_id), 0.0)

            # Pflichtpause addieren wenn Strecke > 4,5h (EU Art. 7)
            if raw_hours > self.limits.break_after_hours:
                raw_hours += self.limits.break_duration_min / 60.0

            # Prüfe ob Einzeltag-Strecke zu lang wäre
            max_daily = self.limits.max_daily_drive(config.driver_count)
            if raw_hours > max_daily * days_gap:
                violations.append(
                    f"{curr.date}: Strecke von {prev.venue_id} nicht erreichbar"
                    f" — {raw_hours:.1f}h Fahrt in {days_gap} Tag(en)"
                    f" (max. {max_daily:.0f}h/Tag, EU 561/2006 Art. 6)"
                )

            # Fahrtzeit gleichmäßig auf Reisetage verteilen
            daily_h = raw_hours / days_gap
            for day_offset in range(days_gap):
                travel_day = prev.date + timedelta(days=day_offset + 1)  # type: ignore[operator]
                daily_drive[travel_day] = daily_drive.get(travel_day, 0.0) + daily_h

        # ── Tägliche Lenkzeit-Prüfung ─────────────────────────────────────────
        extended_days_per_week: dict[int, int] = {}
        for drive_date in sorted(daily_drive.keys()):
            hours = daily_drive[drive_date]
            kw = drive_date.isocalendar()[1]
            extended_used = extended_days_per_week.get(kw, 0)

            ok, msg = self.check_daily_drive(hours, extended_used, config.driver_count)
            if not ok and msg:
                violations.append(f"{drive_date}: {msg}")
            elif hours > self.limits.daily_drive_hours:
                # Verlängerung genutzt
                extended_days_per_week[kw] = extended_used + 1

        # ── Wöchentliche Lenkzeit-Prüfung ────────────────────────────────────
        if daily_drive:
            week_starts: set[date] = set()
            for d in daily_drive:
                week_starts.add(d - timedelta(days=d.weekday()))

            prev_week_hours = 0.0
            for ws in sorted(week_starts):
                week_hours = sum(
                    h for d, h in daily_drive.items()
                    if ws <= d < ws + timedelta(days=7)
                )
                biweek_hours = prev_week_hours + week_hours
                ok, msg = self.check_weekly_drive(week_hours, biweek_hours)
                if not ok and msg:
                    iso_week = ws.isocalendar()[1]
                    violations.append(f"KW {iso_week}/{ws.year}: {msg}")
                prev_week_hours = week_hours

        # ── Aufeinanderfolgende Show-Tage (wöchentliche Ruhe) ─────────────────
        is_nightliner = config.vehicle_type == "nightliner"
        # Occasional Service: mehrere Länder erlaubt = grenzüberschreitende Tour
        is_occasional = len(config.allowed_countries) > 1
        max_consec = self.limits.max_days_without_weekly_rest(
            is_occasional_service=is_nightliner and is_occasional
        )

        consecutive = 1
        for i in range(1, len(sorted_route)):
            prev = sorted_route[i - 1]
            curr = sorted_route[i]
            assert prev.date is not None and curr.date is not None
            gap = (curr.date - prev.date).days
            if gap == 1:
                consecutive += 1
            else:
                consecutive = 1

            if consecutive > max_consec:
                violations.append(
                    f"{curr.date}: {consecutive} aufeinanderfolgende Show-Tage überschreiten"
                    f" das Maximum von {max_consec} (wöchentliche Ruhe fehlt,"
                    f" EU 561/2006 Art. 8)"
                )

        # ── Konfigurations-Grenze für aufeinanderfolgende Shows ───────────────
        if config.max_consecutive_shows < max_consec:
            consecutive = 1
            for i in range(1, len(sorted_route)):
                prev = sorted_route[i - 1]
                curr = sorted_route[i]
                assert prev.date is not None and curr.date is not None
                if (curr.date - prev.date).days == 1:
                    consecutive += 1
                else:
                    consecutive = 1

                if consecutive > config.max_consecutive_shows:
                    violations.append(
                        f"{curr.date}: Konfigurations-Limit für aufeinanderfolgende Shows"
                        f" überschritten: {consecutive} > {config.max_consecutive_shows}"
                    )

        return violations
