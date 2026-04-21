'use client';

import { useEffect, useCallback } from 'react';
import { X, MapPin, Clock, AlertTriangle, CheckCircle2, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { useEvaluateExternalEvent } from '@/hooks/useExternalEvents';
import type { NearbyShow, RadiusConflict, RadiusConflictType } from '../types';

// -------------------------------------------------------------------------
// Gauge-Komponente: großer Kreis mit farblich kodiertem Score
// -------------------------------------------------------------------------
function ProximityGauge({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const color =
    score >= 0.7
      ? 'text-success'
      : score >= 0.3
        ? 'text-warning'
        : 'text-text-muted';
  const ringColor =
    score >= 0.7
      ? 'stroke-success'
      : score >= 0.3
        ? 'stroke-warning'
        : 'stroke-border-default';

  // SVG-Kreis: r=42, Umfang ≈ 263.9
  const circumference = 2 * Math.PI * 42;
  const dashOffset = circumference * (1 - score);

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative h-32 w-32">
        <svg className="h-32 w-32 -rotate-90" viewBox="0 0 100 100">
          {/* Track */}
          <circle
            cx="50"
            cy="50"
            r="42"
            fill="none"
            stroke="currentColor"
            strokeWidth="8"
            className="text-bg-overlay"
          />
          {/* Progress */}
          <circle
            cx="50"
            cy="50"
            r="42"
            fill="none"
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            className={cn('transition-all duration-500', ringColor)}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={cn('text-3xl font-bold tabular-nums', color)}>{pct}</span>
          <span className="text-xs text-text-muted">/ 100</span>
        </div>
      </div>
      <p className="text-sm font-medium text-text-secondary">Proximity-Score</p>
    </div>
  );
}

// -------------------------------------------------------------------------
// Datumsformatierung
// -------------------------------------------------------------------------
function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('de-DE', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

// -------------------------------------------------------------------------
// Empfehlungs-Text
// -------------------------------------------------------------------------
function buildRecommendation(score: number, conflicts: RadiusConflict[]): {
  text: string;
  isPositive: boolean;
} {
  const hasHardConflict = conflicts.some((c) => c.conflict_type === 'both');
  if (hasHardConflict) {
    const names = conflicts
      .filter((c) => c.conflict_type === 'both')
      .map((c) => c.venue_name)
      .join(', ');
    return {
      text: `Achtung: Radius-Konflikt mit ${names}!`,
      isPositive: false,
    };
  }
  if (score >= 0.7) {
    return { text: 'Geografisch günstig, kein Vertragskonflikt ✓', isPositive: true };
  }
  if (score >= 0.3) {
    return { text: 'Akzeptable Lage — weitere Prüfung empfohlen.', isPositive: true };
  }
  return {
    text: 'Geringer Proximity-Wert. Kaum eigene Shows in der Nähe.',
    isPositive: false,
  };
}

const CONFLICT_TYPE_LABELS: Record<RadiusConflictType, string> = {
  distance: 'Distanz-Konflikt',
  time: 'Zeit-Konflikt',
  both: 'Distanz & Zeit-Konflikt',
};

// -------------------------------------------------------------------------
// NearbyShow-Zeile
// -------------------------------------------------------------------------
function NearbyShowRow({ show }: { show: NearbyShow }) {
  return (
    <div className="flex items-start justify-between gap-2 py-2 border-b border-border-subtle last:border-0">
      <div>
        <p className="text-sm font-medium text-text-primary">{show.venue_name}</p>
        <p className="text-xs text-text-muted">
          {show.city} · {formatDate(show.date)}
        </p>
      </div>
      <div className="flex flex-col items-end text-xs text-text-secondary shrink-0 gap-0.5">
        <span className="flex items-center gap-1">
          <MapPin className="h-3 w-3" />
          {show.distance_km.toFixed(0)} km
        </span>
        {show.drive_minutes != null && (
          <span className="flex items-center gap-1">
            <Clock className="h-3 w-3" />
            {show.drive_minutes} min
          </span>
        )}
      </div>
    </div>
  );
}

// -------------------------------------------------------------------------
// RadiusConflict-Karte
// -------------------------------------------------------------------------
function ConflictCard({ conflict }: { conflict: RadiusConflict }) {
  return (
    <div className="rounded-md border border-danger/30 bg-danger/5 p-3 space-y-1">
      <div className="flex items-center gap-1.5">
        <AlertTriangle className="h-4 w-4 text-danger shrink-0" />
        <p className="text-sm font-semibold text-danger">{conflict.venue_name}</p>
      </div>
      <p className="text-xs text-text-secondary">
        {CONFLICT_TYPE_LABELS[conflict.conflict_type]} · Radius: {conflict.clause_km} km ·
        Zeitfenster: −{conflict.clause_days_before} / +{conflict.clause_days_after} Tage
      </p>
    </div>
  );
}

// -------------------------------------------------------------------------
// Props
// -------------------------------------------------------------------------
export interface ProximityDetailSheetProps {
  open: boolean;
  onClose: () => void;
  eventId: string | null;
  tourId: string | null;
  eventName?: string;
}

export function ProximityDetailSheet({
  open,
  onClose,
  eventId,
  tourId,
  eventName,
}: ProximityDetailSheetProps) {
  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    },
    [onClose],
  );

  useEffect(() => {
    if (!open) return;
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [open, handleKeyDown]);

  const { data, isLoading, isError } = useEvaluateExternalEvent(
    open ? eventId : null,
    open ? tourId : null,
  );

  const recommendation =
    data ? buildRecommendation(data.proximity_score, data.radius_conflicts) : null;

  return (
    <>
      {/* Backdrop */}
      {open && (
        <div
          className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Sheet */}
      <div
        className={cn(
          'fixed inset-y-0 right-0 z-50 flex flex-col w-full max-w-md bg-bg-elevated border-l border-border-default shadow-2xl',
          'transition-transform duration-300 ease-in-out',
          open ? 'translate-x-0' : 'translate-x-full',
        )}
        role="dialog"
        aria-modal="true"
        aria-label="Proximity-Details"
      >
        {/* Header */}
        <div className="flex items-center justify-between p-5 border-b border-border-subtle shrink-0">
          <div>
            <h2 className="text-base font-semibold text-text-primary">Proximity-Analyse</h2>
            {eventName && (
              <p className="text-xs text-text-muted mt-0.5 truncate">{eventName}</p>
            )}
          </div>
          <Button variant="ghost" size="icon" onClick={onClose} aria-label="Schließen">
            <X className="h-4 w-4" />
          </Button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-6">
          {!tourId && (
            <div className="rounded-md border border-warning/30 bg-warning/5 p-3 text-sm text-warning">
              Keine aktive Tour ausgewählt. Bitte wähle zuerst eine Tour, um die Analyse zu starten.
            </div>
          )}

          {isLoading && tourId && (
            <div className="flex flex-col items-center justify-center py-12 gap-3 text-text-muted">
              <Loader2 className="h-8 w-8 animate-spin" />
              <span className="text-sm">Analysiere Distanzen…</span>
            </div>
          )}

          {isError && (
            <div className="rounded-md border border-danger/30 bg-danger/5 p-3 text-sm text-danger">
              Fehler beim Laden der Analyse. Bitte versuche es erneut.
            </div>
          )}

          {data && (
            <>
              {/* Gauge */}
              <div className="flex justify-center">
                <ProximityGauge score={data.proximity_score} />
              </div>

              {/* Empfehlung */}
              {recommendation && (
                <div
                  className={cn(
                    'rounded-md border p-3 flex items-start gap-2',
                    recommendation.isPositive
                      ? 'border-success/30 bg-success/5'
                      : 'border-danger/30 bg-danger/5',
                  )}
                >
                  {recommendation.isPositive ? (
                    <CheckCircle2 className="h-4 w-4 text-success shrink-0 mt-0.5" />
                  ) : (
                    <AlertTriangle className="h-4 w-4 text-danger shrink-0 mt-0.5" />
                  )}
                  <p
                    className={cn(
                      'text-sm font-medium',
                      recommendation.isPositive ? 'text-success' : 'text-danger',
                    )}
                  >
                    {recommendation.text}
                  </p>
                </div>
              )}

              {/* Nächste eigene Shows */}
              <section>
                <h3 className="text-sm font-semibold text-text-primary mb-2">
                  Nächste eigene Shows
                </h3>
                {data.nearest_own_shows.length === 0 ? (
                  <p className="text-sm text-text-muted">
                    Keine eigenen Shows in der Nähe gefunden.
                  </p>
                ) : (
                  <div>
                    {data.nearest_own_shows.map((show) => (
                      <NearbyShowRow key={show.show_id} show={show} />
                    ))}
                  </div>
                )}
              </section>

              {/* Radius-Konflikte */}
              {data.radius_conflicts.length > 0 && (
                <section>
                  <h3 className="text-sm font-semibold text-danger mb-2">
                    Radius-Konflikte ({data.radius_conflicts.length})
                  </h3>
                  <div className="space-y-2">
                    {data.radius_conflicts.map((conflict) => (
                      <ConflictCard key={conflict.venue_id} conflict={conflict} />
                    ))}
                  </div>
                </section>
              )}

              {/* Map-Thumbnail wenn Koordinaten vorhanden */}
              {data.lat != null && data.lng != null && (
                <section>
                  <h3 className="text-sm font-semibold text-text-primary mb-2">Karte</h3>
                  <div className="h-36 rounded-md border border-border-subtle bg-bg-overlay flex items-center justify-center">
                    <p className="text-xs text-text-muted">
                      Karte: {data.lat.toFixed(4)}, {data.lng.toFixed(4)}
                      {/* TODO(2026-05): TouringMap-Thumbnail hier einbinden */}
                    </p>
                  </div>
                </section>
              )}
            </>
          )}
        </div>
      </div>
    </>
  );
}
