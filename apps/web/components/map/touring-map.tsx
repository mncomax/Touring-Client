'use client';

import { useEffect, useRef, useState, useCallback } from 'react';
import maplibregl from 'maplibre-gl';
import { useMapLayers } from '@/hooks/useMapLayers';
import { MapControls } from './map-controls';
import { MapLegend } from './map-legend';
import type { LayerVisibility } from './map-controls';
import type { ShowMarker, ExternalEventMarker, RouteSegment, RadiusClause } from './map-markers';

// OpenFreeMap Dark Style — kein API-Key benötigt
const DARK_STYLE = 'https://tiles.openfreemap.org/styles/dark';

// DACH-Zentrum
const DEFAULT_CENTER: [number, number] = [10.4515, 51.1657];
const DEFAULT_ZOOM = 5.5;

export interface TouringMapProps {
  shows: ShowMarker[];
  route?: RouteSegment[];
  radiusClauses?: RadiusClause[];
  externalEvents?: ExternalEventMarker[];
  selectedShowId?: string | null;
  onShowClick?: (showId: string) => void;
  className?: string;
}

export function TouringMap({
  shows,
  route,
  radiusClauses,
  externalEvents,
  selectedShowId,
  onShowClick,
  className,
}: TouringMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [mapLoaded, setMapLoaded] = useState(false);

  const [layerVisibility, setLayerVisibility] = useState<LayerVisibility>({
    shows: true,
    route: true,
    radius: true,
    events: true,
  });

  const { addShowMarkers, addRoute, addRadiusOverlays, addExternalEventMarkers, cleanup } =
    useMapLayers();

  // ── Karten-Initialisierung (nur einmal beim Mount) ───────────────────────
  useEffect(() => {
    if (typeof window === 'undefined' || !containerRef.current) return;

    let mounted = true;

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: DARK_STYLE,
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      attributionControl: false,
    });

    map.addControl(
      new maplibregl.AttributionControl({ compact: true }),
      'bottom-left',
    );

    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right');

    mapRef.current = map;

    map.on('load', () => {
      if (mounted) setMapLoaded(true);
    });

    return () => {
      mounted = false;
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // ── Layer-Update bei Daten- oder Sichtbarkeits-Änderungen ───────────────
  useEffect(() => {
    const map = mapRef.current;
    if (!mapLoaded || !map) return;

    cleanup(map);

    if (layerVisibility.shows) {
      addShowMarkers(map, shows, selectedShowId, onShowClick);
    }
    if (layerVisibility.route && route && route.length > 0) {
      addRoute(map, route);
    }
    if (layerVisibility.radius && radiusClauses && radiusClauses.length > 0) {
      addRadiusOverlays(map, radiusClauses);
    }
    if (layerVisibility.events && externalEvents && externalEvents.length > 0) {
      addExternalEventMarkers(map, externalEvents);
    }
  }, [
    mapLoaded,
    shows,
    route,
    radiusClauses,
    externalEvents,
    selectedShowId,
    onShowClick,
    layerVisibility,
    cleanup,
    addShowMarkers,
    addRoute,
    addRadiusOverlays,
    addExternalEventMarkers,
  ]);

  const toggleLayer = useCallback((layer: keyof LayerVisibility) => {
    setLayerVisibility(prev => ({ ...prev, [layer]: !prev[layer] }));
  }, []);

  return (
    <>
      {/* Pulse-Animation für selektierten Marker */}
      <style>{`
        @keyframes markerPulse {
          0%, 100% { transform: scale(1); opacity: 1; }
          50% { transform: scale(1.15); opacity: 0.85; }
        }
        .marker-pulse { animation: markerPulse 1.6s ease-in-out infinite; }
        .maplibregl-popup-content { padding: 0 !important; background: transparent !important; box-shadow: none !important; }
        .maplibregl-popup-tip { display: none !important; }
      `}</style>

      <div className={`relative w-full h-full overflow-hidden ${className ?? ''}`}>
        <div ref={containerRef} className="w-full h-full" />

        {!mapLoaded && (
          <div className="absolute inset-0 flex items-center justify-center bg-bg-base">
            <span className="text-text-muted text-sm">Karte wird geladen…</span>
          </div>
        )}

        {mapLoaded && (
          <>
            <MapControls
              visibility={layerVisibility}
              onToggle={toggleLayer}
              className="absolute top-3 right-3 z-10"
            />
            <MapLegend className="absolute bottom-10 right-3 z-10" />
          </>
        )}
      </div>
    </>
  );
}
