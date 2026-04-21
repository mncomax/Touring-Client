"""
VRPTW-Solver (Vehicle Routing Problem with Time Windows) für Band-Touren.
Implementiert mit OR-Tools CP-SAT.

Modellierung:
- Knoten: 0 = virtuelles Depot, 1..N = Venues
- Circuit-Constraint (add_circuit): garantiert gültige Reihenfolge
- day_var[v]: ganzzahliger Tag (Offset von start_date) der Show an Venue v
- Hard Constraints:
    - Mandatory Venues: kein Skip-Arc möglich
    - Fixed Shows: day_var wird fixiert
    - Min. Tage zwischen Shows: aus Fahrtdauer + EU 561/2006 Pausenregel
    - Wöchentliche Ruhe: max. max_consec aufeinanderfolgende Show-Tage
- Soft Constraints (Objektiv):
    - Wochenend-Präferenz (Freitag/Samstag)
    - Objective: min_distance | max_shows | max_revenue

Post-hoc: validate_route() prüft vollständige EU 561/2006-Compliance.
"""

from __future__ import annotations

import math
import time
from datetime import date, timedelta
from uuid import UUID

import structlog
from ortools.sat.python import cp_model

from .constraint_checker import ConstraintChecker
from .eu_constraints import EU561Limits
from .models import SolverConfig, SolverResult, SolverShow, SolverVenue

logger = structlog.get_logger(__name__)

# Skalierungsfaktoren für Integer-Arithmetik im CP-SAT
_KM_SCALE = 10      # Dezimeter-Genauigkeit
_WEEKEND_BONUS = 50  # Bonus-Punkte pro Wochenend-Show (gegen Distanzkosten abgewogen)


class VRPSolver:
    def __init__(
        self,
        config: SolverConfig,
        venues: list[SolverVenue],
        fixed_shows: list[SolverShow],
        distance_matrix: dict[tuple[UUID, UUID], float],
        duration_matrix: dict[tuple[UUID, UUID], float],
    ) -> None:
        self.config = config
        self.venues = venues
        self.fixed_shows = fixed_shows
        self.distance_matrix = distance_matrix
        self.duration_matrix = duration_matrix
        self.limits = EU561Limits()
        self.checker = ConstraintChecker(self.limits)
        self._T = (config.end_date - config.start_date).days + 1

    # ── Hilfsmethoden ────────────────────────────────────────────────────────

    @property
    def _max_daily_hours(self) -> float:
        """Max. tägliche Lenkzeit (konservativ: 9h, oder 18h bei Double-Driver)."""
        return self.limits.max_daily_drive(self.config.driver_count)

    def _effective_duration(self, from_id: UUID, to_id: UUID) -> float:
        """
        Fahrtdauer inkl. Pflichtpausen (EU 561/2006 Art. 7).
        Bei Strecken > 4,5h: +45 min Pause wird addiert.
        """
        dur = self.duration_matrix.get((from_id, to_id), 0.0)
        if dur > self.limits.break_after_hours:
            dur += self.limits.break_duration_min / 60.0
        return dur

    def _min_days_between(self, v_i: int, v_j: int) -> int:
        """
        Mindestanzahl Tage zwischen Show v_i und v_j.
        Basiert auf Fahrtdauer / max. täglicher Lenkzeit (gerundet auf).
        """
        dur = self._effective_duration(self.venues[v_i].id, self.venues[v_j].id)
        return max(1, math.ceil(dur / self._max_daily_hours))

    def _is_weekend_day(self, day_offset: int) -> bool:
        """Freitag (4) und Samstag (5) sind die relevanten Spiel-Wochentage."""
        return (self.config.start_date + timedelta(days=day_offset)).weekday() in (4, 5)

    def _is_occasional_service(self) -> bool:
        """
        Occasional Service: mehrere Länder = grenzüberschreitende DACH-Tour.
        Aktiviert 12-Tage-Regel (EU 2024/1006 Mai-Update).
        """
        return len(self.config.allowed_countries) > 1

    # ── Solver-Kern ──────────────────────────────────────────────────────────

    def solve(self, timeout_s: int = 60) -> SolverResult:
        t0 = time.time()
        N = len(self.venues)
        T = self._T  # Tourplanung-Horizon in Tagen

        if N == 0:
            return SolverResult(
                status="infeasible",
                solve_time_s=0.0,
                route=[],
                total_distance_km=0.0,
                total_drive_hours=0.0,
                violations=["Keine Venues angegeben"],
                objective_value=0.0,
            )

        if T <= 0:
            return SolverResult(
                status="infeasible",
                solve_time_s=0.0,
                route=[],
                total_distance_km=0.0,
                total_drive_hours=0.0,
                violations=["Ungültiger Tourplanung-Zeitraum (end_date <= start_date)"],
                objective_value=0.0,
            )

        model = cp_model.CpModel()

        # T dient als Sentinel "nicht eingeplant"
        NULL_DAY = T

        # ── Index-Lookups ────────────────────────────────────────────────────
        vid_to_idx: dict[UUID, int] = {v.id: i for i, v in enumerate(self.venues)}

        mandatory_set: set[int] = {
            vid_to_idx[vid]
            for vid in self.config.mandatory_venue_ids
            if vid in vid_to_idx
        }

        # Fixed shows: Datum ist vorgegeben, Venue ist de facto mandatory
        fixed_map: dict[int, int] = {}
        for show in self.fixed_shows:
            if show.is_fixed and show.date is not None and show.venue_id in vid_to_idx:
                offset = (show.date - self.config.start_date).days
                if 0 <= offset < T:
                    fixed_map[vid_to_idx[show.venue_id]] = offset

        # Fixed venues sind implizit mandatory
        mandatory_set |= set(fixed_map.keys())

        # ── CP-SAT Variablen ─────────────────────────────────────────────────
        # day_var[v] ∈ [0, T]; T = Venue nicht eingeplant (NULL_DAY)
        day_var = [model.new_int_var(0, T, f"day_{v}") for v in range(N)]

        # ── Circuit-Aufbau (Nodes: 0=Depot, 1..N=Venues) ────────────────────
        arc_vars: dict[tuple[int, int], cp_model.BoolVar] = {}
        arcs: list[tuple[int, int, cp_model.BoolVar]] = []

        for i in range(N + 1):
            for j in range(N + 1):
                if i == j:
                    if i == 0:
                        continue  # Depot kein Self-Loop (muss immer Teil des Circuits sein)
                    v = i - 1
                    if v in mandatory_set:
                        continue  # Mandatory Venues müssen besucht werden
                    skip = model.new_bool_var(f"skip_{v}")
                    arc_vars[(i, i)] = skip
                    arcs.append((i, i, skip))
                else:
                    arc = model.new_bool_var(f"arc_{i}_{j}")
                    arc_vars[(i, j)] = arc
                    arcs.append((i, j, arc))

        model.add_circuit(arcs)

        # ── Zeitordnung: day_var konsistent mit Circuit-Reihenfolge ──────────
        for (i, j), arc_lit in arc_vars.items():
            if i == j:
                # Skip-Arc: Venue nicht eingeplant → NULL_DAY
                model.add(day_var[i - 1] == NULL_DAY).only_enforce_if(arc_lit)
                continue
            if j == 0:
                continue  # Zurück zum Depot: keine Zeitbeschränkung
            v_j = j - 1
            if i == 0:
                # Depot → erste Venue: frühestens Tag 0
                model.add(day_var[v_j] >= 0).only_enforce_if(arc_lit)
                model.add(day_var[v_j] < T).only_enforce_if(arc_lit)
            else:
                # Venue v_i → Venue v_j: Mindestabstand einhalten
                v_i = i - 1
                min_d = self._min_days_between(v_i, v_j)
                model.add(day_var[v_j] >= day_var[v_i] + min_d).only_enforce_if(arc_lit)
                model.add(day_var[v_j] < T).only_enforce_if(arc_lit)

        # ── Fixed Shows fixieren ─────────────────────────────────────────────
        for v, day_offset in fixed_map.items():
            model.add(day_var[v] == day_offset)

        # ── Mandatory Venues: NULL_DAY verboten ──────────────────────────────
        for v in mandatory_set:
            model.add(day_var[v] < T)

        # ── Wöchentliche Ruhe (EU 561/2006 Art. 8) ──────────────────────────
        # Max. max_consec aufeinanderfolgende Show-Tage, dann Ruhetag erforderlich.
        # 12-Tage-Regel für DACH-Occasional-Services (EU 2024/1006).
        is_occasional = self._is_occasional_service()
        max_consec = self.limits.max_days_without_weekly_rest(
            is_occasional_service=self.config.vehicle_type == "nightliner" and is_occasional
        )

        # Sliding-Window: In jedem Fenster der Größe max_consec+1 Tage
        # dürfen höchstens max_consec Shows liegen.
        # Hilfsvariablen: iw_{v}_{start_d} = 1 iff day_var[v] ∈ [start_d, start_d+max_consec]
        for start_d in range(T - max_consec):
            end_d = start_d + max_consec  # inklusiv
            in_window: list[cp_model.BoolVar] = []
            for v in range(N):
                ge_v = model.new_bool_var(f"ge_{v}_{start_d}")
                le_v = model.new_bool_var(f"le_{v}_{start_d}")
                iw_v = model.new_bool_var(f"iw_{v}_{start_d}")

                # ge_v ↔ day_var[v] >= start_d
                model.add(day_var[v] >= start_d).only_enforce_if(ge_v)
                model.add(day_var[v] < start_d).only_enforce_if(ge_v.Not())

                # le_v ↔ day_var[v] <= end_d
                model.add(day_var[v] <= end_d).only_enforce_if(le_v)
                model.add(day_var[v] > end_d).only_enforce_if(le_v.Not())

                # iw_v = ge_v AND le_v (Venue ist im Fenster)
                model.add_bool_and([ge_v, le_v]).only_enforce_if(iw_v)
                model.add_bool_or([ge_v.Not(), le_v.Not()]).only_enforce_if(iw_v.Not())

                in_window.append(iw_v)

            model.add(sum(in_window) <= max_consec)

        # ── Objective ────────────────────────────────────────────────────────
        self._build_objective(model, arc_vars, day_var, N)

        # ── Solver ausführen ─────────────────────────────────────────────────
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = float(timeout_s)
        solver.parameters.num_workers = 4
        solver.parameters.log_search_progress = False

        status = solver.solve(model)
        solve_time = time.time() - t0

        logger.info(
            "solver_finished",
            status_name=solver.status_name(status),
            solve_time_s=round(solve_time, 2),
            n_venues=N,
            n_days=T,
            objective=self.config.objective,
            n_mandatory=len(mandatory_set),
        )

        # ── Ergebnis auswerten ───────────────────────────────────────────────
        if status == cp_model.INFEASIBLE:
            return SolverResult(
                status="infeasible",
                solve_time_s=solve_time,
                route=[],
                total_distance_km=0.0,
                total_drive_hours=0.0,
                violations=["Kein gültiger Tourenplan — Constraints sind nicht erfüllbar"],
                objective_value=0.0,
            )

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return SolverResult(
                status="timeout",
                solve_time_s=solve_time,
                route=[],
                total_distance_km=0.0,
                total_drive_hours=0.0,
                violations=[
                    f"Solver-Timeout nach {solve_time:.1f}s"
                    f" — kein Ergebnis innerhalb der Zeit-Begrenzung"
                ],
                objective_value=0.0,
            )

        # ── Lösung extrahieren ───────────────────────────────────────────────
        route_shows = self._extract_route(solver, day_var, N, fixed_map)
        route_shows.sort(key=lambda s: s.date or date.min)

        total_dist, total_drive_h = self._compute_totals(route_shows)

        # EU-Compliance-Check (post-hoc, gibt Violations als Warnungen zurück)
        violations = self.checker.validate_route(
            route_shows, self.duration_matrix, self.config
        )

        return SolverResult(
            status="optimal" if status == cp_model.OPTIMAL else "feasible",
            solve_time_s=solve_time,
            route=route_shows,
            total_distance_km=total_dist,
            total_drive_hours=total_drive_h,
            violations=violations,
            objective_value=float(solver.objective_value),
        )

    # ── Objective-Aufbau ─────────────────────────────────────────────────────

    def _build_objective(
        self,
        model: cp_model.CpModel,
        arc_vars: dict[tuple[int, int], cp_model.BoolVar],
        day_var: list[cp_model.IntVar],
        N: int,
    ) -> None:
        """
        Kombinierte Objective-Funktion basierend auf config.objective.
        Wochenend-Bonus wird als Soft-Constraint auf alle Objectives addiert.
        """
        weekend_terms = self._weekend_bonus_terms(model, day_var, N)

        if self.config.objective == "min_distance":
            dist_terms = []
            for (i, j), lit in arc_vars.items():
                if i == j or i == 0 or j == 0:
                    continue
                dist = self.distance_matrix.get(
                    (self.venues[i - 1].id, self.venues[j - 1].id), 0.0
                )
                if dist > 0:
                    dist_terms.append(int(dist * _KM_SCALE) * lit)

            wknd_weight = _WEEKEND_BONUS * _KM_SCALE if self.config.weekend_focus else 0

            if dist_terms:
                model.minimize(
                    sum(dist_terms) - sum(weekend_terms) * wknd_weight
                )
            elif weekend_terms:
                model.maximize(sum(weekend_terms))

        elif self.config.objective == "max_shows":
            sched_terms = [
                arc_vars[(v + 1, v + 1)].Not()
                for v in range(N)
                if (v + 1, v + 1) in arc_vars
            ]
            # Shows-Count dominiert, Wochenend-Bonus als Tiebreaker
            wknd_weight = 1 if self.config.weekend_focus else 0
            expr_parts = [s * 1000 for s in sched_terms]
            if weekend_terms:
                expr_parts += [w * wknd_weight for w in weekend_terms]
            if expr_parts:
                model.maximize(sum(expr_parts))

        elif self.config.objective == "max_revenue":
            fee_by_venue: dict[UUID, float] = {
                show.venue_id: show.fee_eur for show in self.fixed_shows if show.fee_eur > 0
            }
            rev_terms = []
            for v in range(N):
                fee = fee_by_venue.get(self.venues[v].id, 0.0)
                if fee > 0:
                    skip_lit = arc_vars.get((v + 1, v + 1))
                    if skip_lit is not None:
                        rev_terms.append(int(fee * 100) * skip_lit.Not())

            if rev_terms:
                wknd_weight = 1 if self.config.weekend_focus else 0
                expr_parts = rev_terms
                if weekend_terms:
                    expr_parts = rev_terms + [w * wknd_weight for w in weekend_terms]
                model.maximize(sum(expr_parts))
            else:
                # Fallback auf max_shows wenn keine Umsatz-Daten vorliegen
                sched_terms = [
                    arc_vars[(v + 1, v + 1)].Not()
                    for v in range(N)
                    if (v + 1, v + 1) in arc_vars
                ]
                if sched_terms:
                    model.maximize(sum(sched_terms))

    def _weekend_bonus_terms(
        self,
        model: cp_model.CpModel,
        day_var: list[cp_model.IntVar],
        N: int,
    ) -> list[cp_model.BoolVar]:
        """
        Erzeugt Bonus-Variablen für Wochenend-Shows (Freitag/Samstag).
        Forward-only: at_wknd=1 ↔ day_var[v]=d (via Maximierungs-Incentive korrekt).
        """
        if not self.config.weekend_focus:
            return []

        bonus: list[cp_model.BoolVar] = []
        for v in range(N):
            for d in range(self._T):
                if self._is_weekend_day(d):
                    at_wknd = model.new_bool_var(f"wknd_{v}_{d}")
                    # at_wknd=1 → day_var[v]==d (hard)
                    model.add(day_var[v] == d).only_enforce_if(at_wknd)
                    # Backward via Maximierungs-Incentiv: Solver setzt at_wknd=1
                    # wann immer day_var[v]==d (da es das Objective verbessert)
                    bonus.append(at_wknd)

        return bonus

    # ── Lösung extrahieren ───────────────────────────────────────────────────

    def _extract_route(
        self,
        solver: cp_model.CpSolver,
        day_var: list[cp_model.IntVar],
        N: int,
        fixed_map: dict[int, int],
    ) -> list[SolverShow]:
        """Extrahiert geplante Shows aus der CP-SAT-Lösung."""
        T = self._T
        fee_by_venue: dict[UUID, tuple[float, float, "UUID | None"]] = {}
        for show in self.fixed_shows:
            fee_by_venue[show.venue_id] = (show.fee_eur, show.expenses_eur, show.id)

        shows: list[SolverShow] = []
        for v in range(N):
            d = solver.value(day_var[v])
            if d < T:  # Venue eingeplant (nicht NULL_DAY)
                show_date = self.config.start_date + timedelta(days=d)
                venue = self.venues[v]
                fee, expenses, original_id = fee_by_venue.get(venue.id, (0.0, 0.0, None))
                shows.append(
                    SolverShow(
                        id=original_id,
                        venue_id=venue.id,
                        date=show_date,
                        is_fixed=v in fixed_map,
                        fee_eur=fee,
                        expenses_eur=expenses,
                    )
                )
        return shows

    def _compute_totals(
        self, route: list[SolverShow]
    ) -> tuple[float, float]:
        """Berechnet Gesamtdistanz (km) und Gesamtfahrzeit (h) für eine geordnete Route."""
        total_dist = 0.0
        total_drive = 0.0
        for i in range(1, len(route)):
            prev = route[i - 1]
            curr = route[i]
            leg = (prev.venue_id, curr.venue_id)
            total_dist += self.distance_matrix.get(leg, 0.0)
            total_drive += self.duration_matrix.get(leg, 0.0)
        return total_dist, total_drive
