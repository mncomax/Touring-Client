'use client';

import { useState } from 'react';
import { ChevronDown, ChevronUp, CheckCircle2, XCircle } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { apiFetch } from '@/lib/api';
import { useQueryClient } from '@tanstack/react-query';
import { venueKeys } from '@/hooks/useVenues';
import { toast } from '@/components/ui/toast';
import { cn } from '@/lib/utils';

// ─── Typen ────────────────────────────────────────────────────────────────────

export type DealExtractionStatus = 'pending_review' | 'confirmed' | 'applied' | 'rejected';

export interface DealExtractionField {
  value: unknown;
  confidence: number;
  source_snippet: string | null;
}

export interface DealExtractionRead {
  id: string;
  document_id: string;
  venue_id: string | null;
  extracted_data: Record<string, DealExtractionField>;
  status: DealExtractionStatus;
  reviewed_by: string | null;
  reviewed_at: string | null;
  llm_model: string | null;
  llm_cost_usd: number | null;
  created_at: string;
}

// ─── Confidence-Badge ─────────────────────────────────────────────────────────

function ConfidenceBadge({ confidence }: { confidence: number }) {
  const pct = Math.round(confidence * 100);

  if (confidence > 0.8) {
    return <Badge variant="success">{pct} %</Badge>;
  }
  if (confidence >= 0.5) {
    return <Badge variant="warning">{pct} %</Badge>;
  }
  return <Badge variant="danger">{pct} %</Badge>;
}

// ─── Feld-Label-Mapping (DE) ──────────────────────────────────────────────────

const FIELD_LABELS: Record<string, string> = {
  name: 'Venue-Name',
  city: 'Stadt',
  address: 'Adresse',
  country: 'Land',
  capacity: 'Kapazität',
  rent_amount: 'Garantie / Miete',
  door_deal_artist_percentage: 'Door-Split Künstler (%)',
  door_deal_promoter_percentage: 'Door-Split Veranstalter (%)',
  gema_included: 'GEMA inklusive',
  curfew: 'Curfew',
  load_in_time: 'Load-In',
  radius_clause_km: 'Radius-Klausel (km)',
  stage_size: 'Bühnen-Größe',
  notes: 'Notizen',
};

function labelFor(key: string): string {
  return FIELD_LABELS[key] ?? key.replace(/_/g, ' ');
}

function formatFieldValue(value: unknown): string {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'boolean') return value ? 'Ja' : 'Nein';
  if (typeof value === 'number') return value.toLocaleString('de-DE');
  return String(value);
}

// ─── Einzelnes Feld ───────────────────────────────────────────────────────────

function ExtractionFieldRow({
  fieldKey,
  field,
}: {
  fieldKey: string;
  field: DealExtractionField;
}) {
  const [snippetOpen, setSnippetOpen] = useState(false);
  const hasSnippet = field.source_snippet != null && field.source_snippet.trim().length > 0;

  return (
    <div className="py-3 space-y-1.5">
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-0.5 min-w-0">
          <p className="text-xs text-text-muted">{labelFor(fieldKey)}</p>
          <p
            className={cn(
              'text-sm font-medium',
              field.confidence < 0.5 ? 'text-danger' : 'text-text-primary',
            )}
          >
            {formatFieldValue(field.value)}
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <ConfidenceBadge confidence={field.confidence} />
          {hasSnippet && (
            <button
              type="button"
              onClick={() => setSnippetOpen((v) => !v)}
              aria-label={snippetOpen ? 'Quell-Text ausblenden' : 'Quell-Text anzeigen'}
              className="text-text-muted hover:text-text-primary transition-colors p-0.5 rounded"
            >
              {snippetOpen ? (
                <ChevronUp className="h-4 w-4" />
              ) : (
                <ChevronDown className="h-4 w-4" />
              )}
            </button>
          )}
        </div>
      </div>

      {/* Source-Snippet — aufklappbar */}
      {snippetOpen && field.source_snippet && (
        <div className="mt-2 rounded-md bg-bg-overlay border border-border-subtle px-3 py-2">
          <p className="text-xs text-text-muted mb-1">Quelltext aus Dokument:</p>
          <blockquote className="text-xs text-text-secondary font-mono leading-relaxed whitespace-pre-wrap border-l-2 border-accent/40 pl-3">
            {field.source_snippet}
          </blockquote>
        </div>
      )}
    </div>
  );
}

// ─── Haupt-Komponente ─────────────────────────────────────────────────────────

export interface DealReviewCardProps {
  extraction: DealExtractionRead;
  /** Callback nach erfolgreicher Bestätigung oder Ablehnung */
  onReviewed?: (extraction: DealExtractionRead, action: 'approved' | 'rejected') => void;
}

export function DealReviewCard({ extraction, onReviewed }: DealReviewCardProps) {
  const [approving, setApproving] = useState(false);
  const [rejecting, setRejecting] = useState(false);
  const queryClient = useQueryClient();

  const isActionable = extraction.status === 'pending_review';

  async function handleApprove() {
    setApproving(true);
    try {
      const confirmedData = Object.fromEntries(
        Object.entries(extraction.extracted_data).map(([k, f]) => [k, f.value]),
      );

      const updated = await apiFetch<DealExtractionRead>(
        `/deal-extractions/${extraction.id}/approve`,
        {
          method: 'POST',
          body: {
            venue_id: extraction.venue_id,
            confirmed_data: confirmedData,
          },
        },
      );

      toast.success('Deal bestätigt', 'Die extrahierten Daten wurden auf die Venue übertragen.');

      if (extraction.venue_id) {
        queryClient.invalidateQueries({ queryKey: venueKeys.detail(extraction.venue_id) });
        queryClient.invalidateQueries({ queryKey: venueKeys.all });
      }

      onReviewed?.(updated, 'approved');
    } catch {
      toast.error('Fehler', 'Bestätigung fehlgeschlagen.');
    } finally {
      setApproving(false);
    }
  }

  async function handleReject() {
    setRejecting(true);
    try {
      const updated = await apiFetch<DealExtractionRead>(
        `/deal-extractions/${extraction.id}/reject`,
        { method: 'POST', body: { reason: null } },
      );

      toast.show('Abgelehnt', 'Die Extraktion wurde verworfen.');
      onReviewed?.(updated, 'rejected');
    } catch {
      toast.error('Fehler', 'Ablehnung fehlgeschlagen.');
    } finally {
      setRejecting(false);
    }
  }

  const fields = Object.entries(extraction.extracted_data);
  const lowConfidenceCount = fields.filter(([, f]) => f.confidence < 0.8).length;

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-3">
          <div>
            <CardTitle className="text-base">Deal-Extraktion prüfen</CardTitle>
            <p className="text-xs text-text-muted mt-1">
              Dokument-ID: <span className="font-mono">{extraction.document_id.slice(0, 8)}…</span>
              {extraction.llm_model && (
                <> · Modell: <span className="font-mono">{extraction.llm_model}</span></>
              )}
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            {extraction.status === 'pending_review' && (
              <Badge variant="warning">Ausstehend</Badge>
            )}
            {extraction.status === 'confirmed' && (
              <Badge variant="success">Bestätigt</Badge>
            )}
            {extraction.status === 'applied' && (
              <Badge variant="success">Angewendet</Badge>
            )}
            {extraction.status === 'rejected' && (
              <Badge variant="danger">Abgelehnt</Badge>
            )}
          </div>
        </div>

        {lowConfidenceCount > 0 && isActionable && (
          <div className="mt-2 flex items-center gap-2 text-xs text-warning bg-warning/10 rounded-md px-3 py-2 border border-warning/20">
            <span>⚠</span>
            {lowConfidenceCount} Feld{lowConfidenceCount !== 1 ? 'er' : ''} mit Konfidenz &lt; 80 % — bitte besonders prüfen.
          </div>
        )}
      </CardHeader>

      <CardContent className="pt-0">
        <div className="divide-y divide-border-subtle">
          {fields.map(([key, field]) => (
            <ExtractionFieldRow key={key} fieldKey={key} field={field} />
          ))}
        </div>

        {isActionable && (
          <>
            <Separator className="my-4" />
            <div className="flex items-center justify-end gap-3">
              <Button
                variant="danger"
                size="sm"
                onClick={handleReject}
                disabled={rejecting || approving}
              >
                <XCircle className="h-4 w-4" />
                {rejecting ? 'Wird abgelehnt…' : 'Ablehnen'}
              </Button>
              <Button
                size="sm"
                onClick={handleApprove}
                disabled={approving || rejecting}
              >
                <CheckCircle2 className="h-4 w-4" />
                {approving ? 'Wird bestätigt…' : 'Bestätigen'}
              </Button>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}
