'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiFetch, getApiBaseUrl } from '@/lib/api';
import { createBrowserClient } from '@/lib/supabase/client';

// ─── Domain-Typen ────────────────────────────────────────────────────────────

export type CountryCode = 'DE' | 'AT' | 'CH';
export type CapacityType = 'standing' | 'seated' | 'mixed';
export type ParkingSize = 'small_van' | 'sprinter' | 'nightliner';
/** Wird aus den Venue-Feldern abgeleitet, kein eigenes DB-Feld. */
export type DealType = 'guarantee' | 'door_deal' | 'vs' | 'copro';

export interface VenueContact {
  name: string;
  role: string | null;
  email: string | null;
  phone: string | null;
}

export interface VenueRead {
  id: string;
  user_id: string;
  name: string;
  address: string;
  city: string;
  country: CountryCode;
  postal_code: string | null;
  lat: number | null;
  lng: number | null;
  capacity: number | null;
  capacity_type: CapacityType | null;
  rent_amount: number | null;
  rent_currency: string;
  door_deal_artist_percentage: number | null;
  door_deal_promoter_percentage: number | null;
  gema_included: boolean;
  /** ISO-Time: "HH:MM:SS" */
  curfew: string | null;
  load_in_time: string | null;
  stage_size: string | null;
  has_backline: boolean;
  parking_spots: number | null;
  parking_size: ParkingSize | null;
  radius_clause_km: number | null;
  radius_clause_days_before: number | null;
  radius_clause_days_after: number | null;
  contacts: VenueContact[];
  rating: number | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface VenuePage {
  items: VenueRead[];
  pagination: {
    page: number;
    page_size: number;
    total: number;
  };
}

export interface VenueCreate {
  name: string;
  address: string;
  city: string;
  country: CountryCode;
  capacity?: number | null;
  rent_amount?: number | null;
  notes?: string | null;
}

export type VenueUpdate = Partial<Omit<VenueRead, 'id' | 'user_id' | 'created_at' | 'updated_at'>>;

export interface VenueImportError {
  row_number: number;
  reason: string;
  data: Record<string, unknown> | null;
}

export interface VenueImportResult {
  total_rows: number;
  imported: number;
  failed: number;
  errors: VenueImportError[];
  dry_run: boolean;
}

// ─── Query-Keys ──────────────────────────────────────────────────────────────

export const venueKeys = {
  all: ['venues'] as const,
  list: (search?: string) => ['venues', 'list', search ?? ''] as const,
  detail: (id: string) => ['venues', 'detail', id] as const,
};

// ─── Hooks ───────────────────────────────────────────────────────────────────

export function useVenues(search?: string) {
  return useQuery({
    queryKey: venueKeys.list(search),
    queryFn: () => {
      const params = new URLSearchParams();
      if (search && search.trim().length > 0) params.set('search', search.trim());
      const qs = params.toString();
      return apiFetch<VenuePage>(`/venues${qs ? `?${qs}` : ''}`);
    },
  });
}

export function useVenue(id: string) {
  return useQuery({
    queryKey: venueKeys.detail(id),
    queryFn: () => apiFetch<VenueRead>(`/venues/${id}`),
    enabled: id.length > 0,
  });
}

export function useCreateVenue() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: VenueCreate) =>
      apiFetch<VenueRead>('/venues', { method: 'POST', body: data }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: venueKeys.all });
    },
  });
}

export function useUpdateVenue() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: VenueUpdate }) =>
      apiFetch<VenueRead>(`/venues/${id}`, { method: 'PATCH', body: data }),
    onSuccess: (updated) => {
      queryClient.setQueryData(venueKeys.detail(updated.id), updated);
      queryClient.invalidateQueries({ queryKey: venueKeys.all });
    },
  });
}

export function useDeleteVenue() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      apiFetch<void>(`/venues/${id}`, { method: 'DELETE' }),
    onMutate: async (id: string) => {
      await queryClient.cancelQueries({ queryKey: venueKeys.all });
      // Optimistic Update: Venue sofort aus dem Cache entfernen
      const snapshots = new Map<unknown, unknown>();
      queryClient.getQueriesData<VenuePage>({ queryKey: venueKeys.all }).forEach(([key, data]) => {
        snapshots.set(key, data);
        if (data) {
          queryClient.setQueryData(key, {
            ...data,
            items: data.items.filter((v) => v.id !== id),
          });
        }
      });
      return { snapshots };
    },
    onError: (_err, _id, context) => {
      context?.snapshots.forEach((data, key) => {
        queryClient.setQueryData(key as Parameters<typeof queryClient.setQueryData>[0], data);
      });
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: venueKeys.all });
    },
  });
}

export function useImportVenues() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ file, dryRun }: { file: File; dryRun: boolean }) => {
      // FormData-Upload: Content-Type wird vom Browser mit Boundary gesetzt.
      // Daher direkter fetch statt apiFetch (das würde application/json erzwingen).
      const supabase = createBrowserClient();
      const { data: { session } } = await supabase.auth.getSession();
      const token = session?.access_token;

      const formData = new FormData();
      formData.append('file', file);

      const url = `${getApiBaseUrl()}/venues/import?dry_run=${dryRun}`;
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
          Accept: 'application/json',
        },
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`Import fehlgeschlagen (${response.status})`);
      }
      return response.json() as Promise<VenueImportResult>;
    },
    onSuccess: (_result, { dryRun }) => {
      if (!dryRun) {
        queryClient.invalidateQueries({ queryKey: venueKeys.all });
      }
    },
  });
}
