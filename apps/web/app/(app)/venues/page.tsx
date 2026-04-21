'use client';

import { useState } from 'react';
import { Search, Plus, Upload } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import { Toaster } from '@/components/ui/toaster';
import { useVenues, type VenueRead } from '@/hooks/useVenues';
import { VenueTable } from './components/venue-table';
import { VenueDetailSheet } from './components/venue-detail-sheet';
import { VenueImportDialog } from './components/venue-import-dialog';

// ─── Header ───────────────────────────────────────────────────────────────────

interface VenueListHeaderProps {
  search: string;
  onSearchChange: (v: string) => void;
  onImportClick: () => void;
  onNewClick: () => void;
}

function VenueListHeader({
  search,
  onSearchChange,
  onImportClick,
  onNewClick,
}: VenueListHeaderProps) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
      <div>
        <h1 className="text-2xl font-semibold text-text-primary">Venues</h1>
        <p className="text-sm text-text-secondary mt-0.5">
          Verwalte deine Spielstätten und deren Deal-Konditionen.
        </p>
      </div>
      <div className="flex items-center gap-2">
        <div className="relative w-64">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-text-muted pointer-events-none" />
          <Input
            placeholder="Venue suchen…"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            className="pl-9"
          />
        </div>
        <Button variant="secondary" onClick={onImportClick}>
          <Upload className="h-4 w-4" />
          Import
        </Button>
        <Button onClick={onNewClick}>
          <Plus className="h-4 w-4" />
          Neue Venue
        </Button>
      </div>
    </div>
  );
}

// ─── Fehler-Anzeige ───────────────────────────────────────────────────────────

function ErrorState({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-danger/30 bg-danger/5 px-6 py-10 text-center">
      <p className="text-sm font-medium text-danger">Fehler beim Laden</p>
      <p className="text-xs text-text-muted mt-1">{message}</p>
    </div>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function VenuesPage() {
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [importOpen, setImportOpen] = useState(false);
  const [selectedVenue, setSelectedVenue] = useState<VenueRead | null>(null);
  const [sheetOpen, setSheetOpen] = useState(false);

  const { data, isLoading, isError, error } = useVenues(search || undefined);

  const venues = data?.items ?? [];
  const pagination = data?.pagination ?? { page: 1, page_size: 25, total: 0 };

  function handleRowClick(venue: VenueRead) {
    setSelectedVenue(venue);
    setSheetOpen(true);
  }

  function handleEditClick(venue: VenueRead) {
    setSelectedVenue(venue);
    setSheetOpen(true);
  }

  function handleSheetClose() {
    setSheetOpen(false);
    // Kurze Verzögerung damit die Schließ-Animation abläuft
    setTimeout(() => setSelectedVenue(null), 300);
  }

  function handleNewVenue() {
    // TODO(2026-05): Neues Venue-Formular öffnen (Wave 3d)
    setSelectedVenue(null);
    setSheetOpen(false);
  }

  function handlePageChange(newPage: number) {
    setPage(newPage);
  }

  return (
    <div className="min-h-screen bg-bg-base text-text-primary">
      <div className="max-w-7xl mx-auto px-6 py-8 space-y-6">

        <VenueListHeader
          search={search}
          onSearchChange={(v) => { setSearch(v); setPage(1); }}
          onImportClick={() => setImportOpen(true)}
          onNewClick={handleNewVenue}
        />

        {isError ? (
          <ErrorState
            message={
              error instanceof Error
                ? error.message
                : 'Unbekannter Fehler. Bitte Seite neu laden.'
            }
          />
        ) : (
          <VenueTable
            venues={venues}
            isLoading={isLoading}
            page={page}
            pageSize={pagination.page_size}
            total={pagination.total}
            onPageChange={handlePageChange}
            onRowClick={handleRowClick}
            onEditClick={handleEditClick}
          />
        )}
      </div>

      {/* Detail-Sheet */}
      <VenueDetailSheet
        venue={selectedVenue}
        open={sheetOpen}
        onClose={handleSheetClose}
      />

      {/* Import-Dialog */}
      <VenueImportDialog
        open={importOpen}
        onOpenChange={setImportOpen}
      />

      <Toaster />
    </div>
  );
}
