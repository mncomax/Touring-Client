'use client';

import { useState } from 'react';
import { Pencil, Trash2, Star } from 'lucide-react';
import { Table, THead, TBody, Th, Td, Tr } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { type VenueRead, type DealType, useDeleteVenue } from '@/hooks/useVenues';
import { toast } from '@/components/ui/toast';
import { cn } from '@/lib/utils';

// ─── Hilfsfunktionen ─────────────────────────────────────────────────────────

/** Leitet Deal-Typ aus Venue-Feldern ab, da kein explizites deal_type-Feld vorhanden. */
function inferDealType(venue: VenueRead): DealType | null {
  if (
    venue.door_deal_artist_percentage != null &&
    venue.door_deal_artist_percentage > 0
  ) {
    return 'door_deal';
  }
  if (venue.rent_amount != null && venue.rent_amount > 0) {
    return 'guarantee';
  }
  return null;
}

const DEAL_TYPE_LABELS: Record<DealType, string> = {
  guarantee: 'Garantie',
  door_deal: 'Door-Deal',
  vs: 'Versus',
  copro: 'Co-Pro',
};

const DEAL_TYPE_VARIANTS: Record<DealType, 'info' | 'accent' | 'warning' | 'success'> = {
  guarantee: 'info',
  door_deal: 'accent',
  vs: 'warning',
  copro: 'success',
};

/** Konvertiert Rating 1–10 in 1–5 Sterne (gerundet). */
function ratingToStars(rating: number): number {
  return Math.round(rating / 2);
}

// ─── Sub-Komponenten ─────────────────────────────────────────────────────────

function StarRating({ rating }: { rating: number | null }) {
  if (rating == null) return <span className="text-text-muted text-xs">—</span>;
  const stars = ratingToStars(rating);
  return (
    <span className="flex items-center gap-0.5" title={`${rating}/10`}>
      {Array.from({ length: 5 }).map((_, i) => (
        <Star
          key={i}
          className={cn(
            'h-3.5 w-3.5',
            i < stars ? 'fill-accent text-accent' : 'text-border-default',
          )}
        />
      ))}
    </span>
  );
}

function DealBadge({ venue }: { venue: VenueRead }) {
  const dealType = inferDealType(venue);
  if (!dealType) return <span className="text-text-muted text-xs">—</span>;
  return (
    <Badge variant={DEAL_TYPE_VARIANTS[dealType]}>{DEAL_TYPE_LABELS[dealType]}</Badge>
  );
}

// ─── Delete-Dialog ────────────────────────────────────────────────────────────

interface DeleteDialogProps {
  venue: VenueRead;
  open: boolean;
  onClose: () => void;
}

function DeleteConfirmDialog({ venue, open, onClose }: DeleteDialogProps) {
  const { mutateAsync, isPending } = useDeleteVenue();

  async function handleDelete() {
    try {
      await mutateAsync(venue.id);
      toast.success('Venue gelöscht', `„${venue.name}" wurde erfolgreich entfernt.`);
      onClose();
    } catch {
      toast.error('Fehler', 'Venue konnte nicht gelöscht werden.');
    }
  }

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Venue löschen</DialogTitle>
          <DialogDescription>
            Soll <strong className="text-text-primary">„{venue.name}"</strong> wirklich gelöscht
            werden? Alle verknüpften Shows werden auf Entwurf zurückgesetzt. Diese Aktion kann
            nicht rückgängig gemacht werden.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="secondary" onClick={onClose} disabled={isPending}>
            Abbrechen
          </Button>
          <Button variant="danger" onClick={handleDelete} disabled={isPending}>
            {isPending ? 'Wird gelöscht…' : 'Löschen'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

// ─── Skeleton-Zeilen ──────────────────────────────────────────────────────────

function TableSkeletonRows() {
  return (
    <>
      {Array.from({ length: 6 }).map((_, i) => (
        <Tr key={i}>
          <Td><Skeleton className="h-4 w-36" /></Td>
          <Td><Skeleton className="h-4 w-24" /></Td>
          <Td><Skeleton className="h-4 w-16" /></Td>
          <Td><Skeleton className="h-5 w-20 rounded-full" /></Td>
          <Td><Skeleton className="h-4 w-20" /></Td>
          <Td><div className="flex gap-2"><Skeleton className="h-8 w-8" /><Skeleton className="h-8 w-8" /></div></Td>
        </Tr>
      ))}
    </>
  );
}

// ─── Pagination-Footer ────────────────────────────────────────────────────────

interface PaginationFooterProps {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
}

function PaginationFooter({ page, pageSize, total, onPageChange }: PaginationFooterProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);

  return (
    <div className="flex items-center justify-between px-4 py-3 border-t border-border-subtle text-sm text-text-secondary">
      <span>
        {total === 0 ? 'Keine Einträge' : `${from}–${to} von ${total}`}
      </span>
      <div className="flex items-center gap-2">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onPageChange(page - 1)}
          disabled={page <= 1}
        >
          Zurück
        </Button>
        <span className="tabular-nums px-2">
          Seite {page} / {totalPages}
        </span>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onPageChange(page + 1)}
          disabled={page >= totalPages}
        >
          Weiter
        </Button>
      </div>
    </div>
  );
}

// ─── Haupt-Komponente ─────────────────────────────────────────────────────────

export interface VenueTableProps {
  venues: VenueRead[];
  isLoading?: boolean;
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
  onRowClick: (venue: VenueRead) => void;
  onEditClick: (venue: VenueRead) => void;
}

export function VenueTable({
  venues,
  isLoading = false,
  page,
  pageSize,
  total,
  onPageChange,
  onRowClick,
  onEditClick,
}: VenueTableProps) {
  const [deleteTarget, setDeleteTarget] = useState<VenueRead | null>(null);

  return (
    <>
      <div className="rounded-lg border border-border-default overflow-hidden bg-bg-elevated">
        <Table>
          <THead>
            <Tr>
              <Th>Name</Th>
              <Th>Stadt</Th>
              <Th className="text-right">Kapazität</Th>
              <Th>Deal-Typ</Th>
              <Th>Bewertung</Th>
              <Th className="text-right">Aktionen</Th>
            </Tr>
          </THead>
          <TBody>
            {isLoading ? (
              <TableSkeletonRows />
            ) : venues.length === 0 ? (
              <Tr>
                <Td colSpan={6} className="py-12 text-center text-text-muted">
                  Keine Venues gefunden
                </Td>
              </Tr>
            ) : (
              venues.map((venue) => (
                <Tr
                  key={venue.id}
                  className="cursor-pointer"
                  onClick={() => onRowClick(venue)}
                >
                  <Td className="font-medium">{venue.name}</Td>
                  <Td className="text-text-secondary">{venue.city}</Td>
                  <Td className="text-right tabular-nums text-text-secondary">
                    {venue.capacity != null
                      ? venue.capacity.toLocaleString('de-DE')
                      : '—'}
                  </Td>
                  <Td onClick={(e) => e.stopPropagation()}>
                    <DealBadge venue={venue} />
                  </Td>
                  <Td onClick={(e) => e.stopPropagation()}>
                    <StarRating rating={venue.rating} />
                  </Td>
                  <Td
                    className="text-right"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <div className="flex items-center justify-end gap-1">
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label="Venue bearbeiten"
                        onClick={() => onEditClick(venue)}
                      >
                        <Pencil className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        aria-label="Venue löschen"
                        className="text-danger hover:bg-danger/10"
                        onClick={() => setDeleteTarget(venue)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </Td>
                </Tr>
              ))
            )}
          </TBody>
        </Table>

        <PaginationFooter
          page={page}
          pageSize={pageSize}
          total={total}
          onPageChange={onPageChange}
        />
      </div>

      {deleteTarget && (
        <DeleteConfirmDialog
          venue={deleteTarget}
          open={true}
          onClose={() => setDeleteTarget(null)}
        />
      )}
    </>
  );
}
