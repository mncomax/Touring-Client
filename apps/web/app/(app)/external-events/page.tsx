'use client';

import { useState } from 'react';
import { Plus, CalendarDays, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import {
  useExternalEvents,
  useDeleteExternalEvent,
} from '@/hooks/useExternalEvents';
import { ExternalEventCard } from './components/external-event-card';
import { ProximityDetailSheet } from './components/proximity-detail-sheet';
import { AddExternalEventDialog } from './components/add-external-event-dialog';
import type { ExternalEventType, ExternalEventStatus, ExternalEventsFilters } from './types';

// -------------------------------------------------------------------------
// Filter-Optionen
// -------------------------------------------------------------------------
const TYPE_FILTER_OPTIONS: { value: ExternalEventType | ''; label: string }[] = [
  { value: '', label: 'Alle Typen' },
  { value: 'festival', label: 'Festival' },
  { value: 'guest_appearance', label: 'Gastauftritt' },
  { value: 'private_show', label: 'Blockiert' },
  { value: 'other', label: 'Sonstiges' },
];

const STATUS_FILTER_OPTIONS: { value: ExternalEventStatus | ''; label: string }[] = [
  { value: '', label: 'Alle Status' },
  { value: 'pending', label: 'Ausstehend' },
  { value: 'confirmed', label: 'Bestätigt' },
  { value: 'cancelled', label: 'Abgesagt' },
];

const SELECT_BASE = cn(
  'h-9 rounded-md border border-border-default bg-bg-elevated px-3 text-sm text-text-primary',
  'focus:outline-none focus:ring-2 focus:ring-accent focus:ring-offset-2 focus:ring-offset-bg-base',
  'cursor-pointer',
);

const DATE_INPUT_BASE = cn(
  'h-9 rounded-md border border-border-default bg-bg-elevated px-3 text-sm text-text-primary',
  'focus:outline-none focus:ring-2 focus:ring-accent focus:ring-offset-2 focus:ring-offset-bg-base',
  '[color-scheme:dark]',
);

// -------------------------------------------------------------------------
// Leerer Zustand
// -------------------------------------------------------------------------
function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center py-20 gap-4">
      <div className="h-16 w-16 rounded-full bg-bg-overlay flex items-center justify-center">
        <CalendarDays className="h-8 w-8 text-text-muted" />
      </div>
      <div className="text-center">
        <p className="text-base font-medium text-text-primary">Keine externen Dates</p>
        <p className="text-sm text-text-muted mt-1">
          Füge Festivals und Gastauftritte hinzu, um sie mit deiner Tour zu verknüpfen.
        </p>
      </div>
    </div>
  );
}

// -------------------------------------------------------------------------
// Haupt-Page
// -------------------------------------------------------------------------

/**
 * activeTourId ist der Platzhalter für die aktuell ausgewählte Tour.
 * TODO(2026-05): Aus globalem Tour-Kontext / URL-Param auslesen.
 */
const ACTIVE_TOUR_ID: string | null = null;

export default function ExternalEventsPage() {
  const [addOpen, setAddOpen] = useState(false);
  const [filters, setFilters] = useState<ExternalEventsFilters>({});
  const [sheetEventId, setSheetEventId] = useState<string | null>(null);

  const { data, isLoading, isError } = useExternalEvents(filters);
  const { mutate: deleteEvent } = useDeleteExternalEvent();

  const events = data?.items ?? [];

  function handleEvaluate(id: string) {
    setSheetEventId(id);
  }

  function handleEdit(_id: string) {
    // TODO(2026-05): Edit-Dialog öffnen (Wave 3g)
  }

  function handleDelete(id: string) {
    if (!window.confirm('Externen Date wirklich löschen?')) return;
    deleteEvent(id);
  }

  const activeSheetEvent = events.find((e) => e.id === sheetEventId) ?? null;

  return (
    <>
      <div className="min-h-screen bg-bg-base">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
          {/* Header */}
          <div className="flex items-center justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-text-primary">Externe Dates</h1>
              <p className="text-sm text-text-muted mt-0.5">
                Festivals, Gastauftritte und Blockierungen
              </p>
            </div>
            <Button onClick={() => setAddOpen(true)} className="gap-2 shrink-0">
              <Plus className="h-4 w-4" />
              Hinzufügen
            </Button>
          </div>

          {/* Filter-Leiste */}
          <div className="flex flex-wrap items-center gap-3">
            {/* Typ */}
            <select
              value={filters.type ?? ''}
              onChange={(e) =>
                setFilters((f) => ({
                  ...f,
                  type: e.target.value as ExternalEventType | '',
                }))
              }
              className={SELECT_BASE}
              aria-label="Typ filtern"
            >
              {TYPE_FILTER_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>

            {/* Status */}
            <select
              value={filters.status ?? ''}
              onChange={(e) =>
                setFilters((f) => ({
                  ...f,
                  status: e.target.value as ExternalEventStatus | '',
                }))
              }
              className={SELECT_BASE}
              aria-label="Status filtern"
            >
              {STATUS_FILTER_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  {o.label}
                </option>
              ))}
            </select>

            {/* Datum von */}
            <div className="flex items-center gap-2">
              <label className="text-xs text-text-muted whitespace-nowrap">Von</label>
              <input
                type="date"
                value={filters.date_from ?? ''}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, date_from: e.target.value || undefined }))
                }
                className={DATE_INPUT_BASE}
                aria-label="Datum von"
              />
            </div>

            {/* Datum bis */}
            <div className="flex items-center gap-2">
              <label className="text-xs text-text-muted whitespace-nowrap">Bis</label>
              <input
                type="date"
                value={filters.date_to ?? ''}
                onChange={(e) =>
                  setFilters((f) => ({ ...f, date_to: e.target.value || undefined }))
                }
                className={DATE_INPUT_BASE}
                aria-label="Datum bis"
              />
            </div>

            {/* Filter zurücksetzen */}
            {(filters.type || filters.status || filters.date_from || filters.date_to) && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setFilters({})}
                className="text-text-muted hover:text-text-primary"
              >
                Filter zurücksetzen
              </Button>
            )}
          </div>

          {/* Grid / Inhalt */}
          {isLoading && (
            <div className="flex items-center justify-center py-16 gap-3 text-text-muted">
              <Loader2 className="h-6 w-6 animate-spin" />
              <span className="text-sm">Lade externe Dates…</span>
            </div>
          )}

          {isError && (
            <div className="rounded-md border border-danger/30 bg-danger/5 p-4 text-sm text-danger">
              Fehler beim Laden der externen Dates. Bitte Seite neu laden.
            </div>
          )}

          {!isLoading && !isError && events.length === 0 && <EmptyState />}

          {!isLoading && !isError && events.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {events.map((event) => (
                <ExternalEventCard
                  key={event.id}
                  event={event}
                  onEvaluate={handleEvaluate}
                  onEdit={handleEdit}
                  onDelete={handleDelete}
                />
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Add-Dialog */}
      <AddExternalEventDialog open={addOpen} onOpenChange={setAddOpen} />

      {/* Proximity-Detail-Sheet */}
      <ProximityDetailSheet
        open={sheetEventId !== null}
        onClose={() => setSheetEventId(null)}
        eventId={sheetEventId}
        tourId={ACTIVE_TOUR_ID}
        eventName={activeSheetEvent?.name}
      />
    </>
  );
}
