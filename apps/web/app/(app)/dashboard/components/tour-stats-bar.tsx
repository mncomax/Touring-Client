'use client';

import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import { MapPin, Calendar, Route, AlertCircle } from 'lucide-react';
import { apiFetch } from '@/lib/api';
import { Skeleton } from '@/components/ui/skeleton';

interface Show {
  id: string;
  date: string;
  city: string;
  venue_name: string;
}

interface Tour {
  id: string;
  name: string;
  start_date: string | null;
  end_date: string | null;
  total_shows: number;
  total_distance_km: number | null;
  next_show: Show | null;
  status: string;
}

interface TourListResponse {
  items: Tour[];
  total: number;
}

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString('de-DE', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

function formatDateRange(start: string | null, end: string | null): string {
  if (!start && !end) return '–';
  if (start && end) return `${formatDate(start)} – ${formatDate(end)}`;
  if (start) return `ab ${formatDate(start)}`;
  return `bis ${formatDate(end!)}`;
}

export function TourStatsBar() {
  const { data, isLoading, isError } = useQuery<TourListResponse>({
    queryKey: ['tours', 'active'],
    queryFn: () => apiFetch<TourListResponse>('/tours?status=planning&page_size=1'),
    retry: 1,
  });

  if (isLoading) {
    return (
      <div className="flex items-center gap-6 rounded-xl border border-border-subtle bg-bg-elevated px-6 py-4">
        <Skeleton className="h-5 w-40" />
        <Skeleton className="h-5 w-24" />
        <Skeleton className="h-5 w-32" />
        <Skeleton className="h-5 w-36" />
      </div>
    );
  }

  const tour = data?.items?.[0];

  if (isError || !tour) {
    return (
      <div className="flex items-center gap-3 rounded-xl border border-border-subtle bg-bg-elevated px-6 py-4 text-sm text-text-muted">
        <AlertCircle className="h-4 w-4 shrink-0 text-warning" aria-hidden="true" />
        <span>Keine aktive Tour vorhanden.</span>
        <Link
          href="/tours"
          className="ml-1 text-accent underline-offset-2 hover:underline"
        >
          Neue Tour anlegen
        </Link>
      </div>
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-x-8 gap-y-3 rounded-xl border border-border-subtle bg-bg-elevated px-6 py-4">
      <div className="flex flex-col gap-0.5">
        <span className="text-xs uppercase tracking-wide text-text-muted">Aktive Tour</span>
        <span className="text-sm font-semibold text-text-primary">{tour.name}</span>
        <span className="text-xs text-text-muted">
          {formatDateRange(tour.start_date, tour.end_date)}
        </span>
      </div>

      <StatItem
        icon={<Calendar className="h-4 w-4" aria-hidden="true" />}
        label="Shows"
        value={String(tour.total_shows)}
      />

      {tour.next_show && (
        <StatItem
          icon={<MapPin className="h-4 w-4" aria-hidden="true" />}
          label="Nächste Show"
          value={`${formatDate(tour.next_show.date)} · ${tour.next_show.city}`}
        />
      )}

      {tour.total_distance_km != null && (
        <StatItem
          icon={<Route className="h-4 w-4" aria-hidden="true" />}
          label="Gesamtstrecke"
          value={`${tour.total_distance_km.toLocaleString('de-DE')} km`}
        />
      )}
    </div>
  );
}

interface StatItemProps {
  icon: React.ReactNode;
  label: string;
  value: string;
}

function StatItem({ icon, label, value }: StatItemProps) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-text-muted">{icon}</span>
      <div className="flex flex-col gap-0.5">
        <span className="text-xs uppercase tracking-wide text-text-muted">{label}</span>
        <span className="text-sm font-medium text-text-primary">{value}</span>
      </div>
    </div>
  );
}
