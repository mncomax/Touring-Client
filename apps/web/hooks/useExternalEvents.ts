'use client';

import {
  useQuery,
  useMutation,
  useQueryClient,
  type UseQueryResult,
  type UseMutationResult,
} from '@tanstack/react-query';
import { apiFetch } from '@/lib/api';
import type {
  ExternalEvent,
  ExternalEventCreate,
  ExternalEventPage,
  ExternalEventUpdate,
  ExternalEventWithProximity,
  ExternalEventsFilters,
} from '@/app/(app)/external-events/types';

const QUERY_KEY = 'external-events';

function buildQueryString(filters?: ExternalEventsFilters): string {
  if (!filters) return '';
  const params = new URLSearchParams();
  if (filters.type) params.set('type', filters.type);
  if (filters.status) params.set('status', filters.status);
  if (filters.date_from) params.set('date_from', filters.date_from);
  if (filters.date_to) params.set('date_to', filters.date_to);
  const qs = params.toString();
  return qs ? `?${qs}` : '';
}

export function useExternalEvents(
  filters?: ExternalEventsFilters,
): UseQueryResult<ExternalEventPage> {
  return useQuery({
    queryKey: [QUERY_KEY, filters],
    queryFn: () =>
      apiFetch<ExternalEventPage>(`/external-events${buildQueryString(filters)}`),
  });
}

export function useCreateExternalEvent(): UseMutationResult<
  ExternalEvent,
  Error,
  ExternalEventCreate
> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: ExternalEventCreate) =>
      apiFetch<ExternalEvent>('/external-events', { method: 'POST', body }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: [QUERY_KEY] });
    },
  });
}

export function useUpdateExternalEvent(): UseMutationResult<
  ExternalEvent,
  Error,
  { id: string; body: ExternalEventUpdate }
> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: ExternalEventUpdate }) =>
      apiFetch<ExternalEvent>(`/external-events/${id}`, { method: 'PATCH', body }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: [QUERY_KEY] });
    },
  });
}

export function useDeleteExternalEvent(): UseMutationResult<void, Error, string> {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      apiFetch<void>(`/external-events/${id}`, { method: 'DELETE' }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: [QUERY_KEY] });
    },
  });
}

export function useEvaluateExternalEvent(
  eventId: string | null,
  tourId: string | null,
): UseQueryResult<ExternalEventWithProximity> {
  return useQuery({
    queryKey: [QUERY_KEY, 'evaluate', eventId, tourId],
    queryFn: () =>
      apiFetch<ExternalEventWithProximity>(
        `/external-events/${eventId}/evaluate?tour_id=${tourId}`,
      ),
    enabled: Boolean(eventId && tourId),
    staleTime: 0,
  });
}
