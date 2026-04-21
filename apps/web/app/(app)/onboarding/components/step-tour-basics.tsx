'use client';

import { cn } from '@/lib/utils';
import type { OnboardingData, TourObjective } from '../types';

interface StepTourBasicsProps {
  data: OnboardingData;
  onChange: (update: Partial<OnboardingData>) => void;
}

interface ObjectiveOption {
  value: TourObjective;
  label: string;
  description: string;
}

const OBJECTIVES: ObjectiveOption[] = [
  { value: 'max_shows', label: 'Maximale Shows', description: 'So viele Auftritte wie möglich einplanen' },
  { value: 'min_distance', label: 'Kürzeste Route', description: 'Fahrzeit und Kilometer minimieren' },
  { value: 'max_revenue', label: 'Maximaler Umsatz', description: 'Shows mit höchster Einnahme priorisieren' },
  { value: 'promo', label: 'Promo-Fokus', description: 'Städte mit großem Medien-Echo bevorzugen' },
];

export function StepTourBasics({ data, onChange }: StepTourBasicsProps) {
  return (
    <div>
      <h2 className="text-2xl font-bold text-text-primary mb-1">Tour-Grunddaten</h2>
      <p className="text-text-secondary mb-6">Gib der Tour einen Namen, lege den Zeitraum fest und wähle das Hauptziel.</p>

      <div className="space-y-5">
        {/* Tour-Name */}
        <div>
          <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="tour-name">
            Tour-Name
          </label>
          <input
            id="tour-name"
            type="text"
            value={data.tourName}
            onChange={(e) => onChange({ tourName: e.target.value })}
            placeholder="z.B. Herbst-Tour 2026"
            className={cn(
              'w-full h-10 rounded-md border border-border-default bg-bg-elevated px-3 text-sm text-text-primary',
              'placeholder:text-text-muted',
              'focus:outline-none focus:ring-2 focus:ring-accent focus:ring-offset-2 focus:ring-offset-bg-base',
            )}
          />
        </div>

        {/* Zeitraum */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="start-date">
              Startdatum
            </label>
            <input
              id="start-date"
              type="date"
              value={data.startDate}
              onChange={(e) => onChange({ startDate: e.target.value })}
              className={cn(
                'w-full h-10 rounded-md border border-border-default bg-bg-elevated px-3 text-sm text-text-primary',
                'focus:outline-none focus:ring-2 focus:ring-accent focus:ring-offset-2 focus:ring-offset-bg-base',
                '[color-scheme:dark]',
              )}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="end-date">
              Enddatum
            </label>
            <input
              id="end-date"
              type="date"
              value={data.endDate}
              min={data.startDate || undefined}
              onChange={(e) => onChange({ endDate: e.target.value })}
              className={cn(
                'w-full h-10 rounded-md border border-border-default bg-bg-elevated px-3 text-sm text-text-primary',
                'focus:outline-none focus:ring-2 focus:ring-accent focus:ring-offset-2 focus:ring-offset-bg-base',
                '[color-scheme:dark]',
              )}
            />
          </div>
        </div>

        {/* Hauptziel */}
        <div>
          <p className="text-sm font-medium text-text-secondary mb-2">Hauptziel</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {OBJECTIVES.map((opt) => {
              const isSelected = data.objective === opt.value;
              return (
                <label
                  key={opt.value}
                  className={cn(
                    'flex items-start gap-3 p-3.5 rounded-md border cursor-pointer transition-all duration-150',
                    'hover:border-accent/50 hover:bg-accent/5',
                    isSelected
                      ? 'border-accent bg-accent/10'
                      : 'border-border-subtle bg-bg-elevated',
                  )}
                >
                  <input
                    type="radio"
                    name="objective"
                    value={opt.value}
                    checked={isSelected}
                    onChange={() => onChange({ objective: opt.value })}
                    className="mt-0.5 accent-[#FFC233] shrink-0"
                  />
                  <div>
                    <p className={cn('text-sm font-medium', isSelected ? 'text-accent' : 'text-text-primary')}>
                      {opt.label}
                    </p>
                    <p className="text-xs text-text-muted mt-0.5">{opt.description}</p>
                  </div>
                </label>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
