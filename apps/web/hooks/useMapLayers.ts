'use client';

import { useRef, useCallback } from 'react';
import maplibregl from 'maplibre-gl';
import type { ShowMarker, ExternalEventMarker, RouteSegment, RadiusClause } from '@/components/map/map-markers';

// ── Design Tokens (aus tailwind.config.ts) ──────────────────────────────────
const ACCENT = '#FFC233';
const OFFDAY_COLOR = '#6F6F78';
const FIXED_COLOR = '#F5F5F7';
const RADIUS_RED = '#FF5C5C';
const EVENT_PURPLE = '#A855F7';
const BG_POPUP = '#1C1C21';
const BORDER_POPUP = '#33333A';

// ── Helpers ─────────────────────────────────────────────────────────────────

function isWeekend(dateStr: string): boolean {
  const day = new Date(dateStr).getDay();
  return day === 0 || day === 6;
}

function markerColor(show: ShowMarker): string {
  if (show.isFixed) return FIXED_COLOR;
  if (isWeekend(show.date)) return ACCENT;
  return OFFDAY_COLOR;
}

function showMarkerSvg(color: string, selected: boolean): string {
  const r = selected ? 11 : 8;
  const size = selected ? 38 : 28;
  const pulse = selected
    ? `<circle cx="19" cy="19" r="17" fill="none" stroke="${color}" stroke-width="1.5" opacity="0.45"/>`
    : '';
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 38 38">
    ${pulse}
    <circle cx="19" cy="19" r="${r}" fill="${color}" stroke="#0A0A0B" stroke-width="2.5"/>
    <circle cx="19" cy="19" r="${Math.round(r / 2.2)}" fill="#0A0A0B" opacity="0.3"/>
  </svg>`;
}

function externalEventSvg(): string {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 26 26">
    <polygon points="13,1 25,13 13,25 1,13" fill="${EVENT_PURPLE}" stroke="#0A0A0B" stroke-width="2"/>
    <circle cx="13" cy="13" r="3" fill="#0A0A0B" opacity="0.4"/>
  </svg>`;
}

/**
 * Haversine-Kreis-Polygon mit 64 Punkten für Radius-Overlay.
 * Gibt GeoJSON-kompatible [lon, lat]-Koordinaten zurück (geschlossener Ring).
 */
function circlePolygon(centerLon: number, centerLat: number, radiusKm: number): [number, number][] {
  const POINTS = 64;
  const EARTH_R = 6371;
  const d = radiusKm / EARTH_R;
  const latR = (centerLat * Math.PI) / 180;
  const lonR = (centerLon * Math.PI) / 180;
  const coords: [number, number][] = [];

  for (let i = 0; i <= POINTS; i++) {
    const bearing = (2 * Math.PI * i) / POINTS;
    const lat2 = Math.asin(
      Math.sin(latR) * Math.cos(d) + Math.cos(latR) * Math.sin(d) * Math.cos(bearing),
    );
    const lon2 =
      lonR +
      Math.atan2(
        Math.sin(bearing) * Math.sin(d) * Math.cos(latR),
        Math.cos(d) - Math.sin(latR) * Math.sin(lat2),
      );
    coords.push([(lon2 * 180) / Math.PI, (lat2 * 180) / Math.PI]);
  }
  return coords;
}

function formatDuration(hours: number): string {
  const h = Math.floor(hours);
  const m = Math.round((hours - h) * 60);
  return m > 0 ? `${h}h ${m}min` : `${h}h`;
}

function statusLabel(status: string): string {
  if (status === 'confirmed') return 'Bestätigt';
  if (status === 'cancelled') return 'Abgesagt';
  return 'Option';
}

function statusColor(status: string): string {
  if (status === 'confirmed') return '#3DDC84';
  if (status === 'cancelled') return RADIUS_RED;
  return '#FFB347';
}

// ── Hook ─────────────────────────────────────────────────────────────────────

/**
 * Verwaltet alle MapLibre-Layer und Marker für die TouringMap.
 * Jede add*-Funktion hält internen State über sourceIds/layerIds/markersRef
 * und ermöglicht sauberes Cleanup vor jedem Re-Render.
 */
export function useMapLayers() {
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const sourceIds = useRef<string[]>([]);
  const layerIds = useRef<string[]>([]);

  // ── Cleanup ────────────────────────────────────────────────────────────────
  const cleanup = useCallback((map: maplibregl.Map) => {
    markersRef.current.forEach(m => m.remove());
    markersRef.current = [];

    [...layerIds.current].reverse().forEach(id => {
      try {
        if (map.getLayer(id)) map.removeLayer(id);
      } catch {
        // Layer wurde ggf. bereits entfernt
      }
    });
    [...sourceIds.current].reverse().forEach(id => {
      try {
        if (map.getSource(id)) map.removeSource(id);
      } catch {
        // Source wurde ggf. bereits entfernt
      }
    });

    layerIds.current = [];
    sourceIds.current = [];
  }, []);

  // ── Show-Marker ────────────────────────────────────────────────────────────
  const addShowMarkers = useCallback(
    (
      map: maplibregl.Map,
      shows: ShowMarker[],
      selectedId: string | null | undefined,
      onShowClick?: (id: string) => void,
    ) => {
      shows.forEach(show => {
        const selected = show.id === selectedId;
        const color = markerColor(show);

        const el = document.createElement('div');
        el.innerHTML = showMarkerSvg(color, selected);
        el.style.cursor = 'pointer';
        if (selected) el.classList.add('marker-pulse');

        const popup = new maplibregl.Popup({ offset: 18, closeButton: false, maxWidth: '220px' }).setHTML(
          `<div style="background:${BG_POPUP};border:1px solid ${BORDER_POPUP};border-radius:8px;padding:10px 12px">
            <div style="font-weight:600;color:#F5F5F7;font-size:13px;margin-bottom:3px">${show.city}</div>
            <div style="color:#A8A8B0;font-size:12px">${new Date(show.date).toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' })}</div>
            ${show.venueName ? `<div style="color:#A8A8B0;font-size:12px;margin-top:1px">${show.venueName}</div>` : ''}
            <div style="margin-top:7px;font-size:11px;color:${statusColor(show.status)};font-weight:600">${statusLabel(show.status)}</div>
          </div>`,
        );

        const marker = new maplibregl.Marker({ element: el })
          .setLngLat([show.lon, show.lat])
          .setPopup(popup)
          .addTo(map);

        if (onShowClick) {
          el.addEventListener('click', () => onShowClick(show.id));
        }

        markersRef.current.push(marker);
      });
    },
    [],
  );

  // ── Route-Linie + Segment-Labels ──────────────────────────────────────────
  const addRoute = useCallback((map: maplibregl.Map, route: RouteSegment[]) => {
    if (route.length === 0) return;

    const SOURCE = 'touring-route';
    const LINE_LAYER = 'touring-route-line';

    if (!map.getSource(SOURCE)) {
      map.addSource(SOURCE, {
        type: 'geojson',
        data: {
          type: 'FeatureCollection' as const,
          features: route.map((seg, i) => ({
            type: 'Feature' as const,
            id: i,
            properties: { durationHours: seg.durationHours, distanceKm: seg.distanceKm },
            geometry: {
              type: 'LineString' as const,
              coordinates: [
                [seg.from.lon, seg.from.lat],
                [seg.to.lon, seg.to.lat],
              ],
            },
          })),
        },
      });
      sourceIds.current.push(SOURCE);
    }

    if (!map.getLayer(LINE_LAYER)) {
      map.addLayer({
        id: LINE_LAYER,
        type: 'line',
        source: SOURCE,
        layout: { 'line-join': 'round', 'line-cap': 'round' },
        paint: {
          'line-color': ACCENT,
          'line-width': 3,
          'line-dasharray': [4, 3],
          'line-opacity': 0.85,
        },
      });
      layerIds.current.push(LINE_LAYER);
    }

    // Segment-Label in der Mitte (Fahrtzeit + km)
    route.forEach(seg => {
      const midLon = (seg.from.lon + seg.to.lon) / 2;
      const midLat = (seg.from.lat + seg.to.lat) / 2;

      const el = document.createElement('div');
      el.innerHTML = `<div style="background:${BG_POPUP};border:1px solid ${BORDER_POPUP};border-radius:5px;padding:2px 7px;font-size:11px;color:#A8A8B0;white-space:nowrap;pointer-events:none;user-select:none">
        ${formatDuration(seg.durationHours)} · ${Math.round(seg.distanceKm)} km
      </div>`;
      el.style.pointerEvents = 'none';

      const label = new maplibregl.Marker({ element: el, anchor: 'center' })
        .setLngLat([midLon, midLat])
        .addTo(map);

      markersRef.current.push(label);
    });
  }, []);

  // ── Radius-Overlays (Sperrzonen) ──────────────────────────────────────────
  const addRadiusOverlays = useCallback((map: maplibregl.Map, clauses: RadiusClause[]) => {
    clauses.forEach((clause, i) => {
      const SOURCE = `touring-radius-${i}`;
      const FILL = `touring-radius-fill-${i}`;
      const LINE = `touring-radius-line-${i}`;

      const ring = circlePolygon(clause.centerLon, clause.centerLat, clause.radiusKm);

      if (!map.getSource(SOURCE)) {
        map.addSource(SOURCE, {
          type: 'geojson',
          data: {
            type: 'Feature' as const,
            properties: { venueName: clause.venueName, daysRange: clause.daysRange },
            geometry: { type: 'Polygon' as const, coordinates: [ring] },
          },
        });
        sourceIds.current.push(SOURCE);
      }

      if (!map.getLayer(FILL)) {
        map.addLayer({
          id: FILL,
          type: 'fill',
          source: SOURCE,
          paint: { 'fill-color': RADIUS_RED, 'fill-opacity': 0.13 },
        });
        layerIds.current.push(FILL);
      }

      if (!map.getLayer(LINE)) {
        map.addLayer({
          id: LINE,
          type: 'line',
          source: SOURCE,
          paint: {
            'line-color': RADIUS_RED,
            'line-width': 1.5,
            'line-opacity': 0.55,
            'line-dasharray': [3, 2],
          },
        });
        layerIds.current.push(LINE);
      }
    });
  }, []);

  // ── Externe Events (Festival, Konkurrenz) ─────────────────────────────────
  const addExternalEventMarkers = useCallback((map: maplibregl.Map, events: ExternalEventMarker[]) => {
    events.forEach(event => {
      const el = document.createElement('div');
      el.innerHTML = externalEventSvg();
      el.style.cursor = 'pointer';

      const popup = new maplibregl.Popup({ offset: 14, closeButton: false, maxWidth: '200px' }).setHTML(
        `<div style="background:${BG_POPUP};border:1px solid ${BORDER_POPUP};border-radius:8px;padding:10px 12px">
          <div style="font-weight:600;color:#F5F5F7;font-size:13px;margin-bottom:3px">${event.title}</div>
          <div style="color:${EVENT_PURPLE};font-size:12px">${event.type}</div>
        </div>`,
      );

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([event.lon, event.lat])
        .setPopup(popup)
        .addTo(map);

      markersRef.current.push(marker);
    });
  }, []);

  return {
    addShowMarkers,
    addRoute,
    addRadiusOverlays,
    addExternalEventMarkers,
    cleanup,
  };
}
