'use client';

import dynamic from 'next/dynamic';
import { useMemo } from 'react';
import { useTourStore } from '@/store/tour-store';
import { useTourShows } from '@/hooks/useTourShows';
import type { ShowMarker } from '@/components/map/map-markers';

// SSR-Guard: MapLibre läuft ausschließlich client-side
const TouringMap = dynamic(
  () => import('@/components/map/touring-map').then(m => m.TouringMap),
  {
    ssr: false,
    loading: () => (
      <div className="w-full h-[400px] flex items-center justify-center bg-bg-base rounded-xl">
        <span className="text-text-muted text-sm">Karte wird geladen…</span>
      </div>
    ),
  },
);

export function TourMapWidget() {
  const { activeTourId, activeTourName } = useTourStore();
  const { shows, isLoading } = useTourShows(activeTourId);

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

  return (
    <div className="rounded-xl border border-border-subtle overflow-hidden bg-bg-elevated">
      {/* Widget-Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-border-subtle">
        <span className="text-sm font-semibold text-text-primary">
          {activeTourName ?? 'Aktive Tour'}
        </span>
        {!isLoading && (
          <span className="text-xs text-text-muted">
            {showMarkers.length} {showMarkers.length === 1 ? 'Show' : 'Shows'}
          </span>
        )}
      </div>

      {/* Kompakte Karte (400 px, nur Marker, keine Route-Details) */}
      <div style={{ height: '400px' }}>
        {!activeTourId ? (
          <div className="w-full h-full flex items-center justify-center bg-bg-base">
            <span className="text-text-muted text-sm">Keine aktive Tour ausgewählt</span>
          </div>
        ) : (
          <TouringMap shows={showMarkers} className="w-full h-full" />
        )}
      </div>
    </div>
  );
}
