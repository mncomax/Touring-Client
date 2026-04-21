'use client';

import dynamic from 'next/dynamic';
import { useCallback, useMemo, useState } from 'react';
import { useTour } from '@/hooks/useTour';
import { useTourShows } from '@/hooks/useTourShows';
import type { ShowMarker, RouteSegment } from '@/components/map/map-markers';

// SSR-Guard: MapLibre läuft ausschließlich client-side
const TouringMap = dynamic(
  () => import('@/components/map/touring-map').then(m => m.TouringMap),
  {
    ssr: false,
    loading: () => (
      <div className="w-full h-full flex items-center justify-center bg-bg-base">
        <span className="text-text-muted text-sm">Karte wird geladen…</span>
      </div>
    ),
  },
);

interface MapPanelProps {
  tourId: string;
  /** Solver-Ergebnis-Route (wenn Job erfolgreich, sonst undefined) */
  solverRoute?: RouteSegment[];
}

export function MapPanel({ tourId, solverRoute }: MapPanelProps) {
  const { tour } = useTour(tourId);
  const { shows, isLoading } = useTourShows(tourId);
  const [selectedShowId, setSelectedShowId] = useState<string | null>(null);

  // Nur Shows mit Koordinaten auf der Karte anzeigen
  const showMarkers = useMemo<ShowMarker[]>(
    () =>
      shows
        .filter(s => s.lat !== null && s.lon !== null)
        .map(s => ({
          id: s.id,
          lat: s.lat as number,
          lon: s.lon as number,
          city: s.city,
          date: s.date,
          status: s.status,
          venueName: s.venueName,
          isFixed: s.isFixed,
        })),
    [shows],
  );

  const handleShowClick = useCallback((showId: string) => {
    setSelectedShowId(prev => (prev === showId ? null : showId));
  }, []);

  if (isLoading) {
    return (
      <div className="w-full h-full flex items-center justify-center bg-bg-base rounded-xl">
        <span className="text-text-muted text-sm">Shows werden geladen…</span>
      </div>
    );
  }

  return (
    <div className="w-full h-full flex flex-col gap-0 rounded-xl overflow-hidden border border-border-subtle">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 bg-bg-elevated border-b border-border-subtle shrink-0">
        <span className="text-sm font-semibold text-text-primary">
          {tour?.name ?? 'Tour-Karte'}
        </span>
        <span className="text-xs text-text-muted">
          {showMarkers.length} {showMarkers.length === 1 ? 'Show' : 'Shows'}
          {solverRoute ? ` · Route berechnet` : ''}
        </span>
      </div>

      {/* Karte */}
      <div className="flex-1 min-h-0">
        <TouringMap
          shows={showMarkers}
          route={solverRoute}
          selectedShowId={selectedShowId}
          onShowClick={handleShowClick}
          className="w-full h-full"
        />
      </div>
    </div>
  );
}
