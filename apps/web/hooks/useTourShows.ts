'use client';

// TODO(2026-05): Wave 3b — Echter API-Call via React Query + Supabase
// Stub bis Shows-Service-Endpoint implementiert ist.

export interface ShowData {
  id: string;
  tourId: string;
  city: string;
  venueName: string;
  date: string;
  status: 'confirmed' | 'option' | 'cancelled';
  isFixed: boolean;
  lat: number | null;
  lon: number | null;
}

interface UseTourShowsReturn {
  shows: ShowData[];
  isLoading: boolean;
  error: Error | null;
}

export function useTourShows(_tourId: string | null): UseTourShowsReturn {
  return {
    shows: [],
    isLoading: false,
    error: null,
  };
}
