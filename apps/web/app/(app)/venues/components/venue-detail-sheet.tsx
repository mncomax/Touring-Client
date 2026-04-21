'use client';

import { useCallback, useEffect, useState } from 'react';
import { X, Star, Mail, Phone, User, FileText, ChevronDown, ChevronUp } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { type VenueRead, type VenueUpdate, useUpdateVenue } from '@/hooks/useVenues';
import { toast } from '@/components/ui/toast';
import { cn } from '@/lib/utils';
import { formatCurrency } from '@/lib/format';

// ─── Hilfsfunktionen ─────────────────────────────────────────────────────────

function ratingToStars(rating: number): number {
  return Math.round(rating / 2);
}

function formatTime(t: string | null): string {
  if (!t) return '—';
  // "HH:MM:SS" → "HH:MM"
  return t.slice(0, 5);
}

// ─── Section-Wrapper ──────────────────────────────────────────────────────────

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="space-y-3">
      <h3 className="text-xs font-semibold uppercase tracking-widest text-text-muted">{title}</h3>
      {children}
    </div>
  );
}

function FieldRow({
  label,
  value,
  editMode,
  editElement,
}: {
  label: string;
  value: string | null | undefined;
  editMode: boolean;
  editElement?: React.ReactNode;
}) {
  return (
    <div className="flex items-start justify-between gap-4 py-1.5">
      <span className="text-xs text-text-muted shrink-0 w-40">{label}</span>
      {editMode && editElement ? (
        <div className="flex-1">{editElement}</div>
      ) : (
        <span className="text-sm text-text-primary text-right">{value ?? '—'}</span>
      )}
    </div>
  );
}

// ─── Dokument-Zeile ───────────────────────────────────────────────────────────

interface DocumentRowProps {
  docId: string;
  filename: string;
  onExtract: (docId: string) => void;
}

function DocumentRow({ docId, filename, onExtract }: DocumentRowProps) {
  const [extracting, setExtracting] = useState(false);

  async function handleExtract() {
    setExtracting(true);
    try {
      await onExtract(docId);
      toast.success('Extraktion gestartet', `Deal-Daten werden aus „${filename}" extrahiert.`);
    } finally {
      setExtracting(false);
    }
  }

  return (
    <div className="flex items-center justify-between gap-2 py-1.5">
      <div className="flex items-center gap-2 min-w-0">
        <FileText className="h-4 w-4 text-text-muted shrink-0" />
        <span className="text-sm text-text-primary truncate">{filename}</span>
      </div>
      <Button
        variant="secondary"
        size="sm"
        onClick={handleExtract}
        disabled={extracting}
        className="shrink-0"
      >
        {extracting ? 'Läuft…' : 'Extrahieren'}
      </Button>
    </div>
  );
}

// ─── Bewertungs-Sterne ────────────────────────────────────────────────────────

function StarRatingInput({
  value,
  onChange,
}: {
  value: number | null;
  onChange: (v: number) => void;
}) {
  const stars = value != null ? ratingToStars(value) : 0;
  return (
    <div className="flex gap-1">
      {Array.from({ length: 5 }).map((_, i) => (
        <button
          key={i}
          type="button"
          onClick={() => onChange((i + 1) * 2)}
          className="p-0.5 rounded transition-colors hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
          aria-label={`${(i + 1) * 2} von 10`}
        >
          <Star
            className={cn(
              'h-5 w-5 transition-colors',
              i < stars ? 'fill-accent text-accent' : 'text-border-default hover:text-accent/50',
            )}
          />
        </button>
      ))}
      {value != null && (
        <span className="ml-2 text-sm text-text-secondary self-center">{value}/10</span>
      )}
    </div>
  );
}

// ─── Haupt-Komponente ─────────────────────────────────────────────────────────

interface Document {
  id: string;
  filename: string;
}

export interface VenueDetailSheetProps {
  venue: VenueRead | null;
  open: boolean;
  onClose: () => void;
  /** Optionale Dokument-Liste, die an die Venue geknüpft ist. */
  documents?: Document[];
  onExtractDocument?: (docId: string) => Promise<void>;
}

export function VenueDetailSheet({
  venue,
  open,
  onClose,
  documents = [],
  onExtractDocument,
}: VenueDetailSheetProps) {
  const [editMode, setEditMode] = useState(false);
  const [draft, setDraft] = useState<VenueUpdate>({});
  const { mutateAsync, isPending } = useUpdateVenue();

  // ESC-Taste schließt das Sheet
  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    },
    [onClose],
  );

  useEffect(() => {
    if (!open) return;
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [open, handleKeyDown]);

  // Draft zurücksetzen wenn Venue sich ändert
  useEffect(() => {
    setDraft({});
    setEditMode(false);
  }, [venue?.id]);

  if (!venue) return null;

  function get<K extends keyof VenueRead>(key: K): VenueRead[K] {
    return (draft[key as keyof VenueUpdate] as VenueRead[K] | undefined) ?? venue![key];
  }

  function set<K extends keyof VenueUpdate>(key: K, value: VenueUpdate[K]) {
    setDraft((prev) => ({ ...prev, [key]: value }));
  }

  async function handleSave() {
    if (Object.keys(draft).length === 0) {
      setEditMode(false);
      return;
    }
    try {
      await mutateAsync({ id: venue!.id, data: draft });
      toast.success('Gespeichert', `„${venue!.name}" wurde aktualisiert.`);
      setDraft({});
      setEditMode(false);
    } catch {
      toast.error('Fehler', 'Speichern fehlgeschlagen.');
    }
  }

  function handleCancel() {
    setDraft({});
    setEditMode(false);
  }

  async function handleExtract(docId: string) {
    if (onExtractDocument) await onExtractDocument(docId);
  }

  const capacityBadge =
    venue.capacity != null ? `${venue.capacity.toLocaleString('de-DE')} Pers.` : null;

  return (
    <>
      {/* Overlay */}
      {open && (
        <div
          className="fixed inset-0 z-40 bg-black/40"
          aria-hidden="true"
          onClick={onClose}
        />
      )}

      {/* Sheet */}
      <div
        role="complementary"
        aria-label="Venue-Details"
        className={cn(
          'fixed right-0 top-0 z-50 h-full w-[480px] bg-bg-elevated border-l border-border-default',
          'flex flex-col shadow-2xl transition-transform duration-300 ease-out',
          open ? 'translate-x-0' : 'translate-x-full',
        )}
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-4 px-6 py-5 border-b border-border-subtle">
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-lg font-semibold text-text-primary truncate">
                {get('name') as string}
              </h2>
              {capacityBadge && (
                <Badge variant="default">{capacityBadge}</Badge>
              )}
            </div>
            <p className="text-sm text-text-secondary mt-0.5">
              {get('city') as string}
              {venue.country ? ` · ${venue.country}` : ''}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Sheet schließen"
            className="shrink-0 rounded text-text-muted hover:text-text-primary transition-colors mt-0.5"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Scrollbarer Inhalt */}
        <div className="flex-1 overflow-y-auto px-6 py-5 space-y-6">

          {/* Deal */}
          <Section title="Deal">
            <div className="divide-y divide-border-subtle">
              <FieldRow
                label="Garantie / Miete"
                value={
                  venue.rent_amount != null
                    ? formatCurrency(venue.rent_amount, venue.rent_currency === 'CHF' ? 'CHF' : 'EUR')
                    : null
                }
                editMode={editMode}
                editElement={
                  <Input
                    type="number"
                    value={(draft.rent_amount ?? venue.rent_amount) ?? ''}
                    onChange={(e) => set('rent_amount', e.target.value ? Number(e.target.value) : null)}
                    placeholder="z.B. 2500"
                  />
                }
              />
              <FieldRow
                label="Door-Split Künstler"
                value={
                  venue.door_deal_artist_percentage != null
                    ? `${venue.door_deal_artist_percentage} %`
                    : null
                }
                editMode={editMode}
                editElement={
                  <Input
                    type="number"
                    value={(draft.door_deal_artist_percentage ?? venue.door_deal_artist_percentage) ?? ''}
                    onChange={(e) => set('door_deal_artist_percentage', e.target.value ? Number(e.target.value) : null)}
                    placeholder="z.B. 70"
                  />
                }
              />
              <FieldRow
                label="Door-Split Veranstalter"
                value={
                  venue.door_deal_promoter_percentage != null
                    ? `${venue.door_deal_promoter_percentage} %`
                    : null
                }
                editMode={editMode}
                editElement={
                  <Input
                    type="number"
                    value={(draft.door_deal_promoter_percentage ?? venue.door_deal_promoter_percentage) ?? ''}
                    onChange={(e) => set('door_deal_promoter_percentage', e.target.value ? Number(e.target.value) : null)}
                    placeholder="z.B. 30"
                  />
                }
              />
              <FieldRow
                label="GEMA-Rate"
                value={venue.gema_included ? 'Inklusive' : 'Nicht inklusive'}
                editMode={false}
              />
            </div>
          </Section>

          <Separator />

          {/* Logistik */}
          <Section title="Logistik">
            <div className="divide-y divide-border-subtle">
              <FieldRow
                label="Curfew"
                value={formatTime(venue.curfew)}
                editMode={editMode}
                editElement={
                  <Input
                    type="time"
                    value={(draft.curfew ?? venue.curfew)?.slice(0, 5) ?? ''}
                    onChange={(e) => set('curfew', e.target.value ? `${e.target.value}:00` : null)}
                  />
                }
              />
              <FieldRow
                label="Load-In"
                value={formatTime(venue.load_in_time)}
                editMode={editMode}
                editElement={
                  <Input
                    type="time"
                    value={(draft.load_in_time ?? venue.load_in_time)?.slice(0, 5) ?? ''}
                    onChange={(e) => set('load_in_time', e.target.value ? `${e.target.value}:00` : null)}
                  />
                }
              />
              <FieldRow
                label="Bühnen-Größe"
                value={venue.stage_size}
                editMode={editMode}
                editElement={
                  <Input
                    value={(draft.stage_size ?? venue.stage_size) ?? ''}
                    onChange={(e) => set('stage_size', e.target.value || null)}
                    placeholder="z.B. 8×6m"
                  />
                }
              />
              <FieldRow
                label="Parkplätze"
                value={
                  venue.parking_spots != null
                    ? `${venue.parking_spots} (${venue.parking_size ?? 'k.A.'})`
                    : null
                }
                editMode={false}
              />
              <FieldRow
                label="Backline"
                value={venue.has_backline ? 'Vorhanden' : 'Nicht vorhanden'}
                editMode={false}
              />
              {venue.radius_clause_km != null && (
                <FieldRow
                  label="Radius-Klausel"
                  value={`${venue.radius_clause_km} km · ${venue.radius_clause_days_before ?? '?'} Tage vorher / ${venue.radius_clause_days_after ?? '?'} danach`}
                  editMode={false}
                />
              )}
            </div>
          </Section>

          <Separator />

          {/* Kontakte */}
          <Section title="Kontakte">
            {venue.contacts.length === 0 ? (
              <p className="text-sm text-text-muted">Keine Ansprechpartner hinterlegt.</p>
            ) : (
              <div className="space-y-3">
                {venue.contacts.map((c, i) => (
                  <div
                    key={i}
                    className="rounded-md border border-border-subtle bg-bg-overlay/40 p-3 space-y-1"
                  >
                    <div className="flex items-center gap-2">
                      <User className="h-3.5 w-3.5 text-text-muted" />
                      <span className="text-sm font-medium text-text-primary">{c.name}</span>
                      {c.role && (
                        <span className="text-xs text-text-muted">· {c.role}</span>
                      )}
                    </div>
                    {c.email && (
                      <div className="flex items-center gap-2 pl-5">
                        <Mail className="h-3 w-3 text-text-muted" />
                        <a
                          href={`mailto:${c.email}`}
                          className="text-xs text-info hover:underline"
                        >
                          {c.email}
                        </a>
                      </div>
                    )}
                    {c.phone && (
                      <div className="flex items-center gap-2 pl-5">
                        <Phone className="h-3 w-3 text-text-muted" />
                        <a
                          href={`tel:${c.phone}`}
                          className="text-xs text-text-secondary hover:text-text-primary"
                        >
                          {c.phone}
                        </a>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Section>

          <Separator />

          {/* Bewertung */}
          <Section title="Bewertung">
            {editMode ? (
              <StarRatingInput
                value={(draft.rating ?? venue.rating) as number | null}
                onChange={(v) => set('rating', v)}
              />
            ) : (
              <div className="flex items-center gap-2">
                {venue.rating != null ? (
                  <>
                    {Array.from({ length: 5 }).map((_, i) => (
                      <Star
                        key={i}
                        className={cn(
                          'h-5 w-5',
                          i < ratingToStars(venue.rating!)
                            ? 'fill-accent text-accent'
                            : 'text-border-default',
                        )}
                      />
                    ))}
                    <span className="text-sm text-text-secondary ml-1">{venue.rating}/10</span>
                  </>
                ) : (
                  <span className="text-sm text-text-muted">Noch nicht bewertet</span>
                )}
              </div>
            )}

            {editMode ? (
              <div className="mt-3">
                <label className="text-xs text-text-muted block mb-1">Notizen</label>
                <textarea
                  value={(draft.notes ?? venue.notes) ?? ''}
                  onChange={(e) => set('notes', e.target.value || null)}
                  rows={3}
                  placeholder="Notizen zur Venue…"
                  className="w-full rounded-md border border-border-default bg-bg-elevated px-3 py-2 text-sm text-text-primary placeholder:text-text-muted resize-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                />
              </div>
            ) : venue.notes ? (
              <p className="text-sm text-text-secondary mt-2 leading-relaxed">{venue.notes}</p>
            ) : null}
          </Section>

          {/* Dokumente */}
          {documents.length > 0 && (
            <>
              <Separator />
              <Section title="Dokumente">
                <div className="divide-y divide-border-subtle">
                  {documents.map((doc) => (
                    <DocumentRow
                      key={doc.id}
                      docId={doc.id}
                      filename={doc.filename}
                      onExtract={handleExtract}
                    />
                  ))}
                </div>
              </Section>
            </>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-border-subtle flex items-center justify-end gap-2">
          {editMode ? (
            <>
              <Button variant="secondary" onClick={handleCancel} disabled={isPending}>
                Abbrechen
              </Button>
              <Button onClick={handleSave} disabled={isPending}>
                {isPending ? 'Speichert…' : 'Speichern'}
              </Button>
            </>
          ) : (
            <Button variant="secondary" onClick={() => setEditMode(true)}>
              Bearbeiten
            </Button>
          )}
        </div>
      </div>
    </>
  );
}

// Re-Export für bequemen Import in page.tsx
export type { Document as VenueDocument };
