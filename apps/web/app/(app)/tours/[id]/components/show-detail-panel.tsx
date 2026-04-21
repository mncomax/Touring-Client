'use client';

import { useState, useEffect } from 'react';
import { MapPin, Clock, Euro, Users, FileText, AlertTriangle } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { useTourShows, type ShowRead } from '@/hooks/useTour';
import { apiFetch } from '@/lib/api';

interface ShowDetailPanelProps {
  tourId: string;
  selectedShowId: string | null;
}

const WEEKDAYS_LONG = [
  'Sonntag', 'Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag',
];

function formatFullDate(dateStr: string): string {
  const d = new Date(dateStr);
  return `${WEEKDAYS_LONG[d.getDay()]}, ${d.toLocaleDateString('de-DE', {
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  })}`;
}

function formatCurrency(value: number | null): string {
  if (value == null) return '—';
  return new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(value);
}

interface ShowAlertProps {
  type: 'warning' | 'danger';
  message: string;
}

function ShowAlert({ type, message }: ShowAlertProps) {
  return (
    <div
      className={`flex items-start gap-2 rounded-md border px-3 py-2 text-xs ${
        type === 'danger'
          ? 'border-danger/30 bg-danger/10 text-danger'
          : 'border-warning/30 bg-warning/10 text-warning'
      }`}
    >
      <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
      <span>{message}</span>
    </div>
  );
}

interface ShowEditFormProps {
  show: ShowRead;
  onSaved: () => void;
}

function ShowEditForm({ show, onSaved }: ShowEditFormProps) {
  const [doorsTime, setDoorsTime] = useState(show.doors_time ?? '');
  const [showStart, setShowStart] = useState(show.show_start_time ?? '');
  const [expectedRevenue, setExpectedRevenue] = useState(
    show.expected_revenue?.toString() ?? '',
  );
  const [ticketSales, setTicketSales] = useState(
    show.expected_ticket_sales?.toString() ?? '',
  );
  const [isSaving, setIsSaving] = useState(false);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setIsSaving(true);
    try {
      await apiFetch(`/shows/${show.id}`, {
        method: 'PATCH',
        body: {
          doors_time: doorsTime || null,
          show_start_time: showStart || null,
          expected_revenue: expectedRevenue ? Number(expectedRevenue) : null,
          expected_ticket_sales: ticketSales ? Number(ticketSales) : null,
        },
      });
      onSaved();
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <form onSubmit={handleSave} className="space-y-3 mt-4 pt-4 border-t border-border-subtle">
      <p className="text-xs font-medium text-text-secondary uppercase tracking-wide">Bearbeiten</p>

      <div className="grid grid-cols-2 gap-3">
        <div className="space-y-1">
          <Label htmlFor="doors-time" className="text-xs">Einlass</Label>
          <Input
            id="doors-time"
            type="time"
            value={doorsTime}
            onChange={(e) => setDoorsTime(e.target.value)}
          />
        </div>
        <div className="space-y-1">
          <Label htmlFor="show-start" className="text-xs">Showbeginn</Label>
          <Input
            id="show-start"
            type="time"
            value={showStart}
            onChange={(e) => setShowStart(e.target.value)}
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div className="space-y-1">
          <Label htmlFor="exp-revenue" className="text-xs">Erwarteter Umsatz (€)</Label>
          <Input
            id="exp-revenue"
            type="number"
            min={0}
            step={100}
            placeholder="0"
            value={expectedRevenue}
            onChange={(e) => setExpectedRevenue(e.target.value)}
          />
        </div>
        <div className="space-y-1">
          <Label htmlFor="ticket-sales" className="text-xs">Ticket-Prognose</Label>
          <Input
            id="ticket-sales"
            type="number"
            min={0}
            placeholder="0"
            value={ticketSales}
            onChange={(e) => setTicketSales(e.target.value)}
          />
        </div>
      </div>

      <Button type="submit" size="sm" disabled={isSaving} className="w-full">
        {isSaving ? 'Speichert…' : 'Änderungen speichern'}
      </Button>
    </form>
  );
}

export function ShowDetailPanel({ tourId, selectedShowId }: ShowDetailPanelProps) {
  const { data: showPage, refetch } = useTourShows(tourId);
  const [alerts, setAlerts] = useState<ShowAlertProps[]>([]);

  const show = showPage?.items.find((s) => s.id === selectedShowId) ?? null;

  // Demo-Alerts basierend auf Show-Daten ableiten
  useEffect(() => {
    if (!show) { setAlerts([]); return; }
    const newAlerts: ShowAlertProps[] = [];
    if ((show.drive_km_to_next ?? 0) > 600) {
      newAlerts.push({
        type: 'warning',
        message: `Fahrtstrecke zur nächsten Show übersteigt 600 km (${show.drive_km_to_next} km)`,
      });
    }
    if ((show.drive_minutes_to_next ?? 0) > 540) {
      newAlerts.push({
        type: 'danger',
        message: `Fahrzeit >9h — EU 561/2006-Verstoß möglich (${Math.round((show.drive_minutes_to_next ?? 0) / 60)}h)`,
      });
    }
    setAlerts(newAlerts);
  }, [show]);

  if (!show) {
    return (
      <aside className="flex flex-col h-full bg-bg-base overflow-hidden">
        <div className="px-4 pt-4 pb-2 border-b border-border-subtle shrink-0">
          <h2 className="text-sm font-semibold text-text-primary">Details</h2>
          <p className="text-xs text-text-muted mt-0.5">Show auswählen</p>
        </div>

        {/* Map-Placeholder */}
        <div className="flex-1 flex flex-col">
          <MapPlaceholder />
        </div>
      </aside>
    );
  }

  const isWeekend = (() => {
    const d = new Date(show.date).getDay();
    return d === 5 || d === 6;
  })();

  return (
    <aside className="flex flex-col h-full bg-bg-base overflow-hidden">
      <div className="px-4 pt-4 pb-2 border-b border-border-subtle shrink-0">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-sm font-semibold text-text-primary">
              {show.city ?? 'Show-Details'}
            </h2>
            <p className="text-xs text-text-muted mt-0.5">{formatFullDate(show.date)}</p>
          </div>
          {isWeekend && (
            <Badge variant="accent" className="shrink-0 text-[10px]">Wochenende</Badge>
          )}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-4">
        {/* Map-Placeholder (kompakt) */}
        <MapPlaceholder compact />

        {/* Alerts */}
        {alerts.length > 0 && (
          <div className="space-y-2">
            {alerts.map((alert, i) => (
              <ShowAlert key={i} {...alert} />
            ))}
          </div>
        )}

        {/* Venue-Infos */}
        <div className="space-y-2">
          <p className="text-xs font-medium text-text-secondary uppercase tracking-wide">Venue</p>
          <div className="space-y-1.5">
            <div className="flex items-center gap-2 text-sm text-text-primary">
              <MapPin className="h-4 w-4 text-text-muted shrink-0" />
              <span>{show.venue_name ?? 'Venue ausstehend'}</span>
            </div>
            {show.city && (
              <div className="flex items-center gap-2 text-sm text-text-secondary">
                <div className="w-4 shrink-0" />
                <span>{show.city}</span>
              </div>
            )}
          </div>
        </div>

        {/* Zeiten */}
        <div className="space-y-2">
          <p className="text-xs font-medium text-text-secondary uppercase tracking-wide">Zeiten</p>
          <div className="grid grid-cols-3 gap-2">
            <TimeBlock label="Einlass" value={show.doors_time} />
            <TimeBlock label="Showbeginn" value={show.show_start_time} />
            <TimeBlock label="Ende" value={show.expected_end_time} />
          </div>
        </div>

        {/* Finanzen */}
        <div className="space-y-2">
          <p className="text-xs font-medium text-text-secondary uppercase tracking-wide">Finanzen</p>
          <div className="grid grid-cols-2 gap-2">
            <FinanceBlock
              label="Erwarteter Umsatz"
              value={formatCurrency(show.expected_revenue)}
              icon={<Euro className="h-3.5 w-3.5" />}
            />
            <FinanceBlock
              label="Ticket-Prognose"
              value={show.expected_ticket_sales != null ? `${show.expected_ticket_sales} Tk.` : '—'}
              icon={<Users className="h-3.5 w-3.5" />}
            />
          </div>
        </div>

        {/* Bearbeitungs-Formular */}
        <ShowEditForm show={show} onSaved={() => void refetch()} />
      </div>
    </aside>
  );
}

// ─── Helper-Komponenten ─────────────────────────────────────────────────────

function TimeBlock({ label, value }: { label: string; value: string | null }) {
  return (
    <div className="rounded-md bg-bg-elevated border border-border-subtle px-2.5 py-2">
      <p className="text-[10px] text-text-muted">{label}</p>
      <p className="text-sm font-medium text-text-primary mt-0.5">{value ?? '—'}</p>
    </div>
  );
}

interface FinanceBlockProps {
  label: string;
  value: string;
  icon: React.ReactNode;
}

function FinanceBlock({ label, value, icon }: FinanceBlockProps) {
  return (
    <div className="rounded-md bg-bg-elevated border border-border-subtle px-2.5 py-2">
      <div className="flex items-center gap-1 text-[10px] text-text-muted">
        {icon}
        {label}
      </div>
      <p className="text-sm font-semibold text-text-primary mt-1">{value}</p>
    </div>
  );
}

function MapPlaceholder({ compact = false }: { compact?: boolean }) {
  return (
    <div
      className={`flex flex-col items-center justify-center bg-bg-elevated border border-border-subtle rounded-lg gap-2 text-text-muted ${
        compact ? 'h-36' : 'flex-1 min-h-48'
      }`}
    >
      <MapPin className={compact ? 'h-6 w-6' : 'h-10 w-10'} />
      <div className="text-center">
        <p className={`font-medium text-text-secondary ${compact ? 'text-xs' : 'text-sm'}`}>
          Karte
        </p>
        <p className={`text-text-muted ${compact ? 'text-[10px]' : 'text-xs'} mt-0.5`}>
          Wird in Wave 3e geladen
        </p>
      </div>
    </div>
  );
}
