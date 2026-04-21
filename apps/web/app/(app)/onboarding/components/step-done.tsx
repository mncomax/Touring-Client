'use client';

import type { OnboardingData } from '../types';

interface StepDoneProps {
  data: OnboardingData;
  isSubmitting: boolean;
}

const VEHICLE_LABELS: Record<OnboardingData['vehicleType'], string> = {
  car: 'PKW',
  sprinter: 'Sprinter / Van',
  nightliner: 'Nightliner / Tour-Bus',
};

const OBJECTIVE_LABELS: Record<OnboardingData['objective'], string> = {
  max_shows: 'Maximale Shows',
  min_distance: 'Kürzeste Route',
  max_revenue: 'Maximaler Umsatz',
  promo: 'Promo-Fokus',
};

const COMPLEXITY_LABELS: Record<OnboardingData['complexity'], string> = {
  basic: 'Anfänger',
  normal: 'Erfahren',
  expert: 'Profi',
};

interface SummaryRowProps {
  label: string;
  value: string;
}

function SummaryRow({ label, value }: SummaryRowProps) {
  return (
    <div className="flex justify-between items-start gap-4 py-2.5 border-b border-border-subtle last:border-0">
      <span className="text-sm text-text-secondary">{label}</span>
      <span className="text-sm text-text-primary font-medium text-right">{value}</span>
    </div>
  );
}

function formatDate(iso: string): string {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' });
  } catch {
    return iso;
  }
}

export function StepDone({ data, isSubmitting }: StepDoneProps) {
  return (
    <div>
      <div className="flex items-center gap-3 mb-1">
        <span className="text-3xl">🎉</span>
        <h2 className="text-2xl font-bold text-text-primary">Fast fertig!</h2>
      </div>
      <p className="text-text-secondary mb-6">
        Überprüfe deine Angaben. Du kannst alles später noch ändern.
      </p>

      <div className="rounded-lg border border-border-subtle bg-bg-elevated p-4 mb-6">
        <SummaryRow label="Tour-Name" value={data.tourName || '—'} />
        <SummaryRow
          label="Zeitraum"
          value={`${formatDate(data.startDate)} – ${formatDate(data.endDate)}`}
        />
        <SummaryRow label="Erfahrungslevel" value={COMPLEXITY_LABELS[data.complexity]} />
        <SummaryRow label="Hauptziel" value={OBJECTIVE_LABELS[data.objective]} />
        <SummaryRow label="Fahrzeug" value={VEHICLE_LABELS[data.vehicleType]} />
        <SummaryRow
          label="Fahrer"
          value={data.driverCount === 2 ? '2 (Double-Driver)' : '1 Fahrer'}
        />
        <SummaryRow label="Crew-Größe" value={`${data.crewSize} Personen`} />
        <SummaryRow
          label="Pflicht-Städte"
          value={data.mandatoryCities.length > 0 ? data.mandatoryCities.join(', ') : 'Keine'}
        />
      </div>

      {isSubmitting && (
        <div className="flex items-center gap-3 text-text-secondary text-sm mb-4">
          <svg
            className="animate-spin w-4 h-4 text-accent shrink-0"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
            />
          </svg>
          Tour wird erstellt…
        </div>
      )}
    </div>
  );
}
