'use client';

import { Pencil, Trash2, ScanSearch, Star } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import type { ExternalEvent, ExternalEventType } from '../types';

// -------------------------------------------------------------------------
// Type-Badge-Mapping
// -------------------------------------------------------------------------
const TYPE_LABELS: Record<ExternalEventType, string> = {
  festival: 'Festival',
  guest_appearance: 'Gastauftritt',
  private_show: 'Blockiert',
  other: 'Sonstiges',
};

const TYPE_CLASSES: Record<ExternalEventType, string> = {
  festival:
    'border-purple-500/30 bg-purple-500/10 text-purple-400',
  guest_appearance:
    'border-info/30 bg-info/10 text-info',
  private_show:
    'border-danger/30 bg-danger/10 text-danger',
  other:
    'border-border-default bg-bg-overlay text-text-secondary',
};

// -------------------------------------------------------------------------
// Rating Stars (1-10 → 1-5 Sterne)
// -------------------------------------------------------------------------
function RatingStars({ rating }: { rating: number }) {
  const stars = Math.round(rating / 2);
  return (
    <div className="flex items-center gap-0.5" aria-label={`Bewertung: ${rating} von 10`}>
      {Array.from({ length: 5 }, (_, i) => (
        <Star
          key={i}
          className={cn(
            'h-3.5 w-3.5',
            i < stars
              ? 'fill-accent text-accent'
              : 'fill-none text-border-default',
          )}
        />
      ))}
      <span className="ml-1 text-xs text-text-muted">{rating}/10</span>
    </div>
  );
}

// -------------------------------------------------------------------------
// Proximity-Score-Bar
// -------------------------------------------------------------------------
function ProximityScoreBar({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const barColor =
    score >= 0.7
      ? 'bg-success'
      : score >= 0.3
        ? 'bg-warning'
        : 'bg-text-muted';

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between">
        <span className="text-xs text-text-muted">Proximity</span>
        <span className="text-xs font-medium text-text-secondary">{pct}%</span>
      </div>
      <div className="h-1.5 w-full rounded-full bg-bg-overlay overflow-hidden">
        <div
          className={cn('h-full rounded-full transition-all', barColor)}
          style={{ width: `${pct}%` }}
          role="progressbar"
          aria-valuenow={pct}
          aria-valuemin={0}
          aria-valuemax={100}
        />
      </div>
    </div>
  );
}

// -------------------------------------------------------------------------
// Datumsformatierung
// -------------------------------------------------------------------------
function formatDate(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString('de-DE', { day: '2-digit', month: 'short', year: 'numeric' });
}

// -------------------------------------------------------------------------
// Props
// -------------------------------------------------------------------------
export interface ExternalEventCardProps {
  event: ExternalEvent;
  proximityScore?: number;
  onEvaluate: (id: string) => void;
  onEdit: (id: string) => void;
  onDelete: (id: string) => void;
}

export function ExternalEventCard({
  event,
  proximityScore,
  onEvaluate,
  onEdit,
  onDelete,
}: ExternalEventCardProps) {
  return (
    <Card className="flex flex-col">
      <CardHeader>
        <div className="flex items-start justify-between gap-2">
          <CardTitle className="text-base leading-snug">{event.name}</CardTitle>
          <Badge className={cn('shrink-0', TYPE_CLASSES[event.type])}>
            {TYPE_LABELS[event.type]}
          </Badge>
        </div>
        <p className="text-sm text-text-secondary mt-1">
          {formatDate(event.date)}
          {event.city ? ` · ${event.city}` : ''}
        </p>
      </CardHeader>

      <CardContent className="flex-1 space-y-3">
        {/* GAE */}
        {event.gae != null && (
          <div className="flex items-center gap-1.5">
            <span className="text-xs text-text-muted">GAE</span>
            <span className="text-sm font-medium text-text-primary">
              {event.gae.toLocaleString('de-DE', {
                style: 'currency',
                currency: event.gae_currency ?? 'EUR',
                maximumFractionDigits: 0,
              })}
            </span>
          </div>
        )}

        {/* Rating */}
        {event.rating != null && <RatingStars rating={event.rating} />}

        {/* Proximity Score Bar */}
        {proximityScore != null && <ProximityScoreBar score={proximityScore} />}
      </CardContent>

      <CardFooter className="justify-between">
        <Button
          variant="secondary"
          size="sm"
          onClick={() => onEvaluate(event.id)}
          className="gap-1.5"
        >
          <ScanSearch className="h-3.5 w-3.5" />
          Evaluieren
        </Button>
        <div className="flex gap-1">
          <Button
            variant="ghost"
            size="icon"
            className="h-8 w-8"
            onClick={() => onEdit(event.id)}
            aria-label="Bearbeiten"
          >
            <Pencil className="h-3.5 w-3.5" />
          </Button>
          <Button
            variant="danger"
            size="icon"
            className="h-8 w-8"
            onClick={() => onDelete(event.id)}
            aria-label="Löschen"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </Button>
        </div>
      </CardFooter>
    </Card>
  );
}
