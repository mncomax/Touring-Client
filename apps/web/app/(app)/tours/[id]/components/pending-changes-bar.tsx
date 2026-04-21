'use client';

import { useQuery } from '@tanstack/react-query';
import { AlertTriangle, ChevronRight } from 'lucide-react';
import { apiFetch } from '@/lib/api';
import { useChatStore } from '@/store/chat-store';
import type { ProposedChange } from '@/store/chat-store';

// ─── Typen ────────────────────────────────────────────────────────────────────

interface ProposedChangePage {
  items: ProposedChange[];
  pagination: { page: number; page_size: number; total: number };
}

// ─── Query-Keys ──────────────────────────────────────────────────────────────

export const pendingChangesKeys = {
  byTour: (tourId: string) => ['proposed-changes', 'pending', tourId] as const,
};

// ─── Komponente ──────────────────────────────────────────────────────────────

interface PendingChangesBarProps {
  tourId: string;
}

export function PendingChangesBar({ tourId }: PendingChangesBarProps) {
  const openChat = useChatStore((s) => s.openChat);

  const { data } = useQuery({
    queryKey: pendingChangesKeys.byTour(tourId),
    queryFn: () =>
      apiFetch<ProposedChangePage>(
        `/proposed-changes?status=pending&tour_id=${tourId}&page_size=100`,
      ),
    refetchInterval: 30_000, // alle 30s refreshen
    staleTime: 15_000,
  });

  const count = data?.pagination.total ?? 0;

  if (count === 0) return null;

  return (
    <div
      role="alert"
      aria-live="polite"
      className="flex items-center justify-between gap-3 px-5 py-2 bg-accent/10 border-b border-accent/30 text-sm"
    >
      <div className="flex items-center gap-2 text-accent">
        <AlertTriangle className="h-4 w-4 shrink-0" />
        <span className="font-medium">
          {count === 1
            ? '1 offener Änderungsvorschlag'
            : `${count} offene Änderungsvorschläge`}
        </span>
      </div>
      <button
        type="button"
        onClick={openChat}
        className="inline-flex items-center gap-1 text-xs font-medium text-accent hover:text-accent-hover transition-colors"
        aria-label="Chat öffnen und Änderungsvorschläge anzeigen"
      >
        Alle anzeigen
        <ChevronRight className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}
