'use client';

import { useState, useEffect } from 'react';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import {
  useTour,
  useUpdateTour,
  useUpdateTourParameters,
  useSubmitSolverJob,
  useSolverJobStatus,
  type TourRead,
  type TourParameters,
  type JobRead,
} from '@/hooks/useTour';
import { SolverStatusBar } from './solver-status-bar';

interface ParameterPanelProps {
  tourId: string;
}

const COUNTRIES = [
  { code: 'AT', label: 'Österreich' },
  { code: 'CH', label: 'Schweiz' },
  { code: 'NL', label: 'Niederlande' },
  { code: 'BE', label: 'Belgien' },
  { code: 'FR', label: 'Frankreich' },
  { code: 'PL', label: 'Polen' },
];

const VEHICLE_OPTIONS: { value: TourParameters['vehicle_type']; label: string }[] = [
  { value: 'car', label: 'PKW' },
  { value: 'sprinter', label: 'Sprinter' },
  { value: 'nightliner', label: 'Nightliner' },
];

type GoalValue = TourRead['goal'];

const GOAL_OPTIONS: { value: GoalValue; label: string }[] = [
  { value: 'max_revenue', label: 'Max. Umsatz' },
  { value: 'max_utilization', label: 'Max. Auslastung' },
  { value: 'min_distance', label: 'Min. Strecke' },
  { value: 'promo_focus', label: 'Promo-Fokus' },
];

export function ParameterPanel({ tourId }: ParameterPanelProps) {
  const { data: tour } = useTour(tourId);
  const updateTour = useUpdateTour(tourId);
  const updateParams = useUpdateTourParameters(tourId);
  const submitSolver = useSubmitSolverJob(tourId);

  const [activeJob, setActiveJob] = useState<JobRead | null>(null);

  // ── Basis ──────────────────────────────────────────────────────────────
  const [tourName, setTourName] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [goal, setGoal] = useState<GoalValue>('max_revenue');
  const [currency] = useState('EUR');

  // ── Route ──────────────────────────────────────────────────────────────
  const [startCity, setStartCity] = useState('');
  const [endCity, setEndCity] = useState('');
  const [mandatoryCities, setMandatoryCities] = useState<string[]>([]);
  const [cityInput, setCityInput] = useState('');
  const [allowedCountries, setAllowedCountries] = useState<string[]>(['AT', 'CH']);

  // ── Fahrzeug ────────────────────────────────────────────────────────────
  const [vehicleType, setVehicleType] = useState<TourParameters['vehicle_type']>('sprinter');
  const [driverCount, setDriverCount] = useState(1);
  const [crewSize, setCrewSize] = useState(4);

  // ── Constraints ─────────────────────────────────────────────────────────
  const [maxKmPerDay, setMaxKmPerDay] = useState(500);
  const [maxConsecutiveShows, setMaxConsecutiveShows] = useState(5);
  const [weekendFocus, setWeekendFocus] = useState(true);

  // Felder aus Server-Daten befüllen
  useEffect(() => {
    if (!tour) return;
    setTourName(tour.name);
    setStartDate(tour.start_date);
    setEndDate(tour.end_date);
    setGoal(tour.goal ?? 'max_revenue');
    setStartCity(tour.start_city ?? '');
    setEndCity(tour.end_city ?? '');
    setMandatoryCities(tour.must_play_cities ?? []);
    setAllowedCountries(['AT', 'CH']); // Default; wird ggf. aus parameters geladen
    setVehicleType(
      tour.transport_mode === 'pkw'
        ? 'car'
        : (tour.transport_mode as TourParameters['vehicle_type']),
    );
    setDriverCount(tour.has_double_driver ? 2 : 1);
    setCrewSize(tour.travel_party_size);
  }, [tour]);

  function addMandatoryCity() {
    const trimmed = cityInput.trim();
    if (trimmed && !mandatoryCities.includes(trimmed)) {
      setMandatoryCities((prev) => [...prev, trimmed]);
    }
    setCityInput('');
  }

  function removeMandatoryCity(city: string) {
    setMandatoryCities((prev) => prev.filter((c) => c !== city));
  }

  function toggleCountry(code: string) {
    setAllowedCountries((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code],
    );
  }

  async function handleSaveAndRun() {
    await updateTour.mutateAsync({
      name: tourName,
      start_date: startDate,
      end_date: endDate,
      goal,
      start_city: startCity || null,
      end_city: endCity || null,
      must_play_cities: mandatoryCities,
      travel_party_size: crewSize,
      has_double_driver: driverCount === 2,
      transport_mode:
        vehicleType === 'car' ? 'pkw' : (vehicleType as 'sprinter' | 'nightliner'),
    });

    await updateParams.mutateAsync({
      start_city: startCity || null,
      end_city: endCity || null,
      mandatory_cities: mandatoryCities,
      allow_border_crossings: allowedCountries,
      max_drive_km_per_day: maxKmPerDay,
      max_consecutive_shows: maxConsecutiveShows,
      weekend_focus: weekendFocus,
      vehicle_type: vehicleType,
      driver_count: driverCount,
      crew_size: crewSize,
    });

    const job = await submitSolver.mutateAsync();
    setActiveJob(job);
  }

  const isSaving =
    updateTour.isPending || updateParams.isPending || submitSolver.isPending;

  return (
    <aside className="flex flex-col h-full bg-bg-base border-r border-border-subtle overflow-hidden">
      <div className="px-4 pt-4 pb-2 border-b border-border-subtle shrink-0">
        <h2 className="text-sm font-semibold text-text-primary">Parameter</h2>
        <p className="text-xs text-text-muted mt-0.5">Solver-Einstellungen & Constraints</p>
      </div>

      <div className="flex-1 overflow-y-auto px-4 pt-3 pb-4">
        <Tabs defaultValue="basis">
          <TabsList className="w-full grid grid-cols-4 mb-4">
            <TabsTrigger value="basis">Basis</TabsTrigger>
            <TabsTrigger value="route">Route</TabsTrigger>
            <TabsTrigger value="fahrzeug">Fahrzeug</TabsTrigger>
            <TabsTrigger value="constraints">Constraints</TabsTrigger>
          </TabsList>

          {/* ── Basis-Tab ─────────────────────────────────────────────── */}
          <TabsContent value="basis" className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="param-name">Tour-Name</Label>
              <Input
                id="param-name"
                value={tourName}
                onChange={(e) => setTourName(e.target.value)}
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <Label htmlFor="param-start">Startdatum</Label>
                <Input
                  id="param-start"
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="param-end">Enddatum</Label>
                <Input
                  id="param-end"
                  type="date"
                  value={endDate}
                  min={startDate}
                  onChange={(e) => setEndDate(e.target.value)}
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label>Hauptziel</Label>
              <div className="grid grid-cols-2 gap-2">
                {GOAL_OPTIONS.map((opt) => (
                  <label
                    key={opt.value}
                    className={`flex items-center gap-2 rounded-md border px-2.5 py-2 text-xs cursor-pointer transition-colors ${
                      goal === opt.value
                        ? 'border-accent bg-accent-muted/20 text-accent'
                        : 'border-border-default text-text-secondary hover:bg-bg-overlay'
                    }`}
                  >
                    <input
                      type="radio"
                      name="goal"
                      value={opt.value ?? ''}
                      checked={goal === opt.value}
                      onChange={() => setGoal(opt.value)}
                      className="sr-only"
                    />
                    {opt.label}
                  </label>
                ))}
              </div>
            </div>

            <div className="space-y-1.5">
              <Label>Währung</Label>
              <div className="flex items-center gap-2 px-3 py-2 rounded-md border border-border-default bg-bg-overlay text-sm text-text-secondary">
                {currency} — Euro
              </div>
            </div>
          </TabsContent>

          {/* ── Route-Tab ─────────────────────────────────────────────── */}
          <TabsContent value="route" className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="param-startcity">Startstadt</Label>
              <Input
                id="param-startcity"
                placeholder="z.B. Berlin"
                value={startCity}
                onChange={(e) => setStartCity(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="param-endcity">Endstadt</Label>
              <Input
                id="param-endcity"
                placeholder="z.B. Hamburg"
                value={endCity}
                onChange={(e) => setEndCity(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label>Pflicht-Städte (HARD)</Label>
              <div className="flex gap-2">
                <Input
                  placeholder="Stadt hinzufügen…"
                  value={cityInput}
                  onChange={(e) => setCityInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') { e.preventDefault(); addMandatoryCity(); }
                  }}
                />
                <Button type="button" variant="secondary" size="sm" onClick={addMandatoryCity}>
                  +
                </Button>
              </div>
              {mandatoryCities.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mt-1">
                  {mandatoryCities.map((city) => (
                    <span
                      key={city}
                      className="inline-flex items-center gap-1 rounded-full bg-bg-overlay border border-border-subtle px-2.5 py-0.5 text-xs text-text-secondary"
                    >
                      {city}
                      <button
                        type="button"
                        onClick={() => removeMandatoryCity(city)}
                        className="text-text-muted hover:text-danger ml-0.5"
                        aria-label={`${city} entfernen`}
                      >
                        ×
                      </button>
                    </span>
                  ))}
                </div>
              )}
            </div>

            <div className="space-y-2">
              <Label>Erlaubte Länder</Label>
              <div className="grid grid-cols-2 gap-2">
                {COUNTRIES.map((c) => (
                  <label
                    key={c.code}
                    className="flex items-center gap-2 text-sm text-text-secondary cursor-pointer"
                  >
                    <input
                      type="checkbox"
                      checked={allowedCountries.includes(c.code)}
                      onChange={() => toggleCountry(c.code)}
                      className="rounded border-border-default accent-accent h-3.5 w-3.5"
                    />
                    {c.label}
                  </label>
                ))}
              </div>
            </div>
          </TabsContent>

          {/* ── Fahrzeug-Tab ──────────────────────────────────────────── */}
          <TabsContent value="fahrzeug" className="space-y-4">
            <div className="space-y-2">
              <Label>Fahrzeugtyp</Label>
              <div className="flex gap-2">
                {VEHICLE_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => setVehicleType(opt.value)}
                    className={`flex-1 rounded-md border px-3 py-2 text-sm transition-colors ${
                      vehicleType === opt.value
                        ? 'border-accent bg-accent-muted/20 text-accent'
                        : 'border-border-default text-text-secondary hover:bg-bg-overlay'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="param-drivers">Fahrer-Anzahl</Label>
              <div className="flex gap-2">
                {[1, 2].map((n) => (
                  <button
                    key={n}
                    type="button"
                    onClick={() => setDriverCount(n)}
                    disabled={vehicleType === 'car' && n === 2}
                    className={`flex-1 rounded-md border px-3 py-2 text-sm transition-colors disabled:opacity-40 disabled:cursor-not-allowed ${
                      driverCount === n
                        ? 'border-accent bg-accent-muted/20 text-accent'
                        : 'border-border-default text-text-secondary hover:bg-bg-overlay'
                    }`}
                  >
                    {n === 1 ? '1 Fahrer' : '2 Fahrer (Double)'}
                  </button>
                ))}
              </div>
              {vehicleType === 'car' && (
                <p className="text-xs text-text-muted">Double-Driver nur für Sprinter/Nightliner verfügbar.</p>
              )}
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label htmlFor="param-crew">Crew-Größe</Label>
                <span className="text-sm font-medium text-text-primary">{crewSize}</span>
              </div>
              <input
                id="param-crew"
                type="range"
                min={1}
                max={30}
                value={crewSize}
                onChange={(e) => setCrewSize(Number(e.target.value))}
                className="w-full accent-accent"
              />
              <div className="flex justify-between text-xs text-text-muted">
                <span>1</span>
                <span>30</span>
              </div>
            </div>
          </TabsContent>

          {/* ── Constraints-Tab ───────────────────────────────────────── */}
          <TabsContent value="constraints" className="space-y-5">
            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label>Max. km/Tag</Label>
                <span className="text-sm font-medium text-text-primary">{maxKmPerDay} km</span>
              </div>
              <input
                type="range"
                min={100}
                max={1000}
                step={50}
                value={maxKmPerDay}
                onChange={(e) => setMaxKmPerDay(Number(e.target.value))}
                className="w-full accent-accent"
              />
              <div className="flex justify-between text-xs text-text-muted">
                <span>100 km</span>
                <span>1.000 km</span>
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <Label>Max. Shows hintereinander</Label>
                <span className="text-sm font-medium text-text-primary">{maxConsecutiveShows}</span>
              </div>
              <input
                type="range"
                min={1}
                max={14}
                value={maxConsecutiveShows}
                onChange={(e) => setMaxConsecutiveShows(Number(e.target.value))}
                className="w-full accent-accent"
              />
              <div className="flex justify-between text-xs text-text-muted">
                <span>1</span>
                <span>14</span>
              </div>
            </div>

            <div className="flex items-center justify-between rounded-md border border-border-default px-3 py-2.5">
              <div>
                <p className="text-sm text-text-primary">Wochenend-Fokus</p>
                <p className="text-xs text-text-muted mt-0.5">Shows bevorzugt Fr–So planen</p>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={weekendFocus}
                onClick={() => setWeekendFocus((prev) => !prev)}
                className={`relative inline-flex h-6 w-11 shrink-0 rounded-full border-2 border-transparent transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                  weekendFocus ? 'bg-accent' : 'bg-bg-overlay border border-border-default'
                }`}
              >
                <span
                  className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow-lg ring-0 transition-transform ${
                    weekendFocus ? 'translate-x-5' : 'translate-x-0'
                  }`}
                />
              </button>
            </div>
          </TabsContent>
        </Tabs>
      </div>

      {/* ── Solver-Bereich ──────────────────────────────────────────────── */}
      <div className="shrink-0 border-t border-border-subtle px-4 py-3 space-y-3">
        <SolverStatusBar activeJob={activeJob} />

        <Button
          className="w-full"
          size="lg"
          onClick={handleSaveAndRun}
          disabled={isSaving}
        >
          {isSaving ? 'Wird gestartet…' : 'Solver starten'}
        </Button>

        {(updateTour.isError || updateParams.isError || submitSolver.isError) && (
          <p className="text-xs text-danger text-center">
            Fehler beim Starten. Bitte erneut versuchen.
          </p>
        )}
      </div>
    </aside>
  );
}
