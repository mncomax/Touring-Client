'use client';

import { useQuery, type UseQueryResult } from '@tanstack/react-query';
import { apiFetch } from '@/lib/api';

// ─── Domain-Typen (spiegeln das Backend-Schema weather.py) ──────────────────

export type WeatherRiskLevel = 'low' | 'medium' | 'high';

export interface WeatherData {
  date: string;
  temp_max_c: number | null;
  temp_min_c: number | null;
  precipitation_mm: number | null;
  wind_speed_kmh: number | null;
  weather_code: number | null;
  weather_description: string | null;
  is_historical: boolean;
  risk_level: WeatherRiskLevel;
}

export interface BatchWeatherRequest {
  show_id: string;
  lat: number;
  lon: number;
  date: string;
}

export interface BatchWeatherResponse {
  show_id: string;
  weather: WeatherData | null;
  error: string | null;
}

// ─── Query-Keys ─────────────────────────────────────────────────────────────

export const weatherKeys = {
  show: (showId: string) => ['weather', 'show', showId] as const,
  batch: (showIds: string[]) => ['weather', 'batch', ...showIds.sort()] as const,
};

// ─── Hooks ──────────────────────────────────────────────────────────────────

/**
 * Wetterdaten für eine einzelne Show.
 * Deaktiviert wenn showId null — verhindert unnötige Requests.
 */
export function useShowWeather(showId: string | null): UseQueryResult<WeatherData> {
  return useQuery({
    queryKey: weatherKeys.show(showId ?? ''),
    queryFn: () => apiFetch<WeatherData>(`/shows/${showId}/weather`),
    enabled: Boolean(showId),
    staleTime: 1000 * 60 * 15, // 15 min — Wetter ändert sich nicht schnell
    gcTime: 1000 * 60 * 60,    // 1 h im Cache halten
    retry: 1,
  });
}

/**
 * Batch-Wetter für mehrere Shows gleichzeitig (Show-Timeline-Übersicht).
 * Deaktiviert wenn Liste leer ist.
 *
 * Sendet Koordinaten + Datum direkt mit — kein separater DB-Lookup im Backend.
 */
export function useBatchWeather(
  shows: BatchWeatherRequest[],
): UseQueryResult<BatchWeatherResponse[]> {
  const showIds = shows.map((s) => s.show_id);
  return useQuery({
    queryKey: weatherKeys.batch(showIds),
    queryFn: () =>
      apiFetch<BatchWeatherResponse[]>('/weather/batch', {
        method: 'POST',
        body: shows,
      }),
    enabled: shows.length > 0,
    staleTime: 1000 * 60 * 15,
    gcTime: 1000 * 60 * 60,
    retry: 1,
  });
}
