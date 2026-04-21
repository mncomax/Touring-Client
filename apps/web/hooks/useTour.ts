'use client';

// TODO(2026-05): Wave 3b — Echter API-Call via React Query + Supabase
// Stub bis Tour-Service-Endpoint implementiert ist.

export interface TourData {
  id: string;
  name: string;
  status: 'draft' | 'active' | 'completed';
  artistName: string;
  startDate: string | null;
  endDate: string | null;
  createdAt: string;
}

interface UseTourReturn {
  tour: TourData | null;
  isLoading: boolean;
  error: Error | null;
}

export function useTour(_tourId: string | null): UseTourReturn {
  return {
    tour: null,
    isLoading: false,
    error: null,
  };
}
