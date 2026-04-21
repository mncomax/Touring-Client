"""
EU-Lenk- und Ruhezeiten nach Verordnung (EG) Nr. 561/2006
inkl. Mai-2024-Update für Occasional/Charter Services (EU 2024/1006).

Diese Werte sind gesetzlich fixiert — KEINE kreativen Anpassungen!
Quelle: https://eur-lex.europa.eu/legal-content/DE/TXT/?uri=CELEX:32006R0561
"""

from dataclasses import dataclass


@dataclass
class EU561Limits:
    # ── Tägliche Lenkzeit (Art. 6 EU 561/2006) ──────────────────────────────
    # Standard: max. 9 Stunden pro Tag (24h-Periode ab Ende der letzten Ruhezeit)
    daily_drive_hours: float = 9.0
    # Verlängerung: max. 2× pro Woche auf 10 Stunden erlaubt
    daily_drive_hours_extended: float = 10.0
    extended_drive_days_per_week: int = 2

    # ── Pause (Art. 7 EU 561/2006) ───────────────────────────────────────────
    # Spätestens nach 4,5h Fahrt: 45 min Pause (oder Split 15+30 min)
    break_after_hours: float = 4.5
    break_duration_min: int = 45

    # ── Wöchentliche Lenkzeit (Art. 6 Abs. 2–3 EU 561/2006) ─────────────────
    weekly_drive_hours: float = 56.0
    biweekly_drive_hours: float = 90.0

    # ── Tägliche Ruhezeit (Art. 8 EU 561/2006) ──────────────────────────────
    # Standard: min. 11h ununterbrochen
    daily_rest_hours: float = 11.0
    # Reduziert: 9h erlaubt, max. 3× pro Woche
    daily_rest_hours_reduced: float = 9.0
    reduced_rest_days_per_week: int = 3

    # ── Wöchentliche Ruhezeit (Art. 8 Abs. 6–8 EU 561/2006 + EU 2020/1057) ──
    # Standard: min. 45h nach max. 6 Arbeitstagen
    weekly_rest_hours: float = 45.0
    # Reduzierte Wochenruhe: 24h erlaubt (Schuld: 21h innerhalb 3 Wochen nachholen)
    weekly_rest_reduced: float = 24.0
    # KRITISCH (EU-Richtlinie 2020/1057): 45h-Ruhe NICHT im Fahrzeug verbringen
    weekly_rest_not_in_vehicle: bool = True

    # ── 12-Tage-Regel für Occasional Services (EU 2024/1006, Mai 2024) ───────
    # Gilt für: grenzüberschreitende Touren mit >2 Tagen Dauer und >24h im Zielland
    # → Fast alle internationalen Band-Touren (DACH) fallen darunter!
    twelve_day_rule_available: bool = True
    # Max. Lenkzeit pro Tag bei Anwendung der 12-Tage-Regel
    twelve_day_max_hours: float = 10.0

    # ── Double-Driver (Art. 8 Abs. 5 EU 561/2006) ───────────────────────────
    # 2 Fahrer im Wechsel: beide dürfen je 9h fahren → effektiv 18h/Tag möglich
    # Ruhezeiten gelten pro Fahrer (einer fährt, anderer ruht im Nightliner)
    double_driver_daily_multiplier: float = 2.0

    # ── Grenzwartezeiten (nicht EU 561, aber logistisch relevant) ────────────
    # Schweiz: Carnet ATA + Zollabfertigung
    swiss_border_wait_min: int = 45
    # UK (Post-Brexit, V2+)
    uk_border_wait_min: int = 60

    def max_daily_drive(self, driver_count: int = 1) -> float:
        """
        Maximale tägliche Lenkzeit basierend auf Fahreranzahl.
        Double-Driver: effektiv 18h (zwei Fahrer je 9h).
        """
        if driver_count >= 2:
            return self.daily_drive_hours * self.double_driver_daily_multiplier
        return self.daily_drive_hours  # konservativ: 9h (ohne optionale Verlängerung)

    def max_days_without_weekly_rest(self, is_occasional_service: bool = False) -> int:
        """
        Max. aufeinanderfolgende Arbeitstage vor Wochenpause.
        Occasional Services (DACH-Tour): 12 Tage (Mai-2024-Update).
        Normaler Betrieb: 6 Tage.
        """
        return 12 if (self.twelve_day_rule_available and is_occasional_service) else 6
