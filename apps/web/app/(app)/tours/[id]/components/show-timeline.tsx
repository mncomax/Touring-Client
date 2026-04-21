'use client';

import { Plus, Clock, Navigation } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { useTourShows, type ShowRead } from '@/hooks/useTour';

const WEEKDAYS = ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'];

function formatDate(dateStr: string): { day: string; weekday: string; isWeekend: boolean } {
  const d = new Date(dateStr);
  const dayNum = d.getDay();
  return {
    day: d.toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit' }),
    weekday: WEEKDAYS[dayNum],
    isWeekend: dayNum === 5 || dayNum === 6,
  };
}

function showStatusLabel(status: ShowRead['status']): string {
  switch (status) {
    case 'confirmed': return 'Bestätigt';
    case 'tentative': return 'Tentativ';
    case 'cancelled': return 'Abgesagt';
  }
}

function showStatusVariant(status: ShowRead['status']): 'success' | 'warning' | 'danger' | 'default' {
  switch (status) {
    case 'confirmed': return 'success';
    case 'tentative': return 'warning';
    case 'cancelled': return 'danger';
  }
}

interface ShowCardProps {
  show: ShowRead;
  isSelected: boolean;
  onSelect: () => void;
}

function ShowCard({ show, isSelected, onSelect }: ShowCardProps) {
  const { day, weekday, isWeekend } = formatDate(show.date);

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={onSelect}
      onKeyDown={(e) => e.key === 'Enter' && onSelect()}
      className={`group relative flex gap-3 rounded-lg border px-3 py-2.5 cursor-pointer transition-all ${
        isSelected
          ? 'border-accent bg-accent-muted/10 shadow-sm'
          : 'border-border-subtle bg-bg-elevated hover:border-border-default hover:bg-bg-overlay'
      }`}
    >
      {/* Datum-Block */}
      <div
        className={`flex flex-col items-center justify-center rounded-md px-2.5 py-1.5 shrink-0 min-w-[44px] ${
          isWeekend ? 'bg-accent text-bg-base' : 'bg-bg-overlay text-text-secondary'
        }`}
      >
        <span className="text-xs font-medium leading-none">{weekday}</span>
        <span className="text-sm font-bold leading-tight mt-0.5">{day}</span>
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-2">
          <p className="text-sm font-medium text-text-primary truncate">
            {show.city ?? 'Stadt unbekannt'}
          </p>
          <Badge variant={showStatusVariant(show.status)} className="shrink-0 text-[10px]">
            {showStatusLabel(show.status)}
          </Badge>
        </div>
        <p className="text-xs text-text-muted truncate mt-0.5">
          {show.venue_name ?? 'Venue ausstehend'}
        </p>

        {/* Hover: Fahrtzeit zur nächsten Show */}
        {(show.drive_km_to_next ?? show.drive_minutes_to_next) && (
          <div className="hidden group-hover:flex items-center gap-3 mt-1.5 text-[10px] text-text-muted">
            {show.drive_km_to_next != null && (
              <span className="flex items-center gap-1">
                <Navigation className="h-3 w-3" />
                {show.drive_km_to_next} km
              </span>
            )}
            {show.drive_minutes_to_next != null && (
              <span className="flex items-center gap-1">
                <Clock className="h-3 w-3" />
                {Math.floor(show.drive_minutes_to_next / 60)}h{' '}
                {show.drive_minutes_to_next % 60}min
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

interface OffDayDividerProps {
  count: number;
}

function OffDayDivider({ count }: OffDayDividerProps) {
  return (
    <div className="flex items-center gap-2 py-1">
      <div className="flex-1 h-px bg-border-subtle" />
      <span className="text-[10px] text-text-muted shrink-0">
        {count} {count === 1 ? 'Off-Day' : 'Off-Days'}
      </span>
      <div className="flex-1 h-px bg-border-subtle" />
    </div>
  );
}

interface AddShowButtonProps {
  onClick: () => void;
}

function AddShowButton({ onClick }: AddShowButtonProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="flex items-center justify-center gap-1.5 w-full rounded-md border border-dashed border-border-subtle py-2 text-xs text-text-muted hover:border-accent hover:text-accent transition-colors"
    >
      <Plus className="h-3.5 w-3.5" />
      Show hinzufügen
    </button>
  );
}

interface ShowTimelineProps {
  tourId: string;
  selectedShowId: string | null;
  onSelectShow: (showId: string) => void;
  onAddShow?: () => void;
}

export function ShowTimeline({ tourId, selectedShowId, onSelectShow, onAddShow }: ShowTimelineProps) {
  const { data: showPage, isLoading, isError } = useTourShows(tourId);

  const shows = showPage?.items ?? [];

  if (isLoading) {
    return (
      <div className="flex flex-col gap-2 p-4">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-16 rounded-lg bg-bg-elevated animate-pulse" />
        ))}
      </div>
    );
  }

  if (isError) {
    return (
      <div className="flex items-center justify-center h-full p-4">
        <p className="text-sm text-danger">Fehler beim Laden der Shows.</p>
      </div>
    );
  }

  /** Shows nach Datum gruppieren; Off-Days als Trennbalken darstellen */
  const renderItems: React.ReactNode[] = [];
  let offDayBuffer = 0;

  // Sortiert nach Datum
  const sorted = [...shows].sort((a, b) => a.date.localeCompare(b.date));

  for (let i = 0; i < sorted.length; i++) {
    const show = sorted[i];

    if (show.is_off_day) {
      offDayBuffer++;
      continue;
    }

    if (offDayBuffer > 0) {
      renderItems.push(
        <OffDayDivider key={`off-${i}`} count={offDayBuffer} />,
      );
      offDayBuffer = 0;
    }

    renderItems.push(
      <ShowCard
        key={show.id}
        show={show}
        isSelected={selectedShowId === show.id}
        onSelect={() => onSelectShow(show.id)}
      />,
    );

    // "Show hinzufügen"-Button nach jeder Show
    renderItems.push(
      <AddShowButton key={`add-${show.id}`} onClick={() => onAddShow?.()} />,
    );
  }

  if (offDayBuffer > 0) {
    renderItems.push(
      <OffDayDivider key="off-end" count={offDayBuffer} />,
    );
  }

  return (
    <div className="flex flex-col h-full bg-bg-base border-r border-border-subtle overflow-hidden">
      <div className="px-4 pt-4 pb-2 border-b border-border-subtle shrink-0 flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold text-text-primary">Timeline</h2>
          <p className="text-xs text-text-muted mt-0.5">
            {sorted.filter((s) => !s.is_off_day).length} Shows
          </p>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-2">
        {/* Erster Add-Button oben */}
        <AddShowButton onClick={() => onAddShow?.()} />

        {shows.length === 0 ? (
          <div className="text-center py-8">
            <p className="text-sm text-text-muted">
              Noch keine Shows geplant.
            </p>
            <p className="text-xs text-text-muted mt-1">
              Starte den Solver oder füge Shows manuell hinzu.
            </p>
          </div>
        ) : (
          renderItems
        )}
      </div>
    </div>
  );
}
