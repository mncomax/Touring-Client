'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Plus, Calendar, Music2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useTours, type TourSummary, type TourStatus } from '@/hooks/useTour';
import { TourCreateDialog } from './[id]/components/tour-create-dialog';
import { formatDate } from '@/lib/format';

const STATUS_LABEL: Record<TourStatus, string> = {
  draft: 'Entwurf',
  planning: 'Planung',
  confirmed: 'Bestätigt',
  ongoing: 'Laufend',
  completed: 'Abgeschlossen',
};

const STATUS_VARIANT: Record<TourStatus, 'default' | 'warning' | 'success' | 'accent' | 'info'> = {
  draft: 'default',
  planning: 'warning',
  confirmed: 'success',
  ongoing: 'accent',
  completed: 'info',
};

function TourCard({ tour }: { tour: TourSummary }) {
  return (
    <Link href={`/tours/${tour.id}`} className="block group">
      <Card className="transition-all hover:border-accent hover:shadow-md h-full">
        <CardHeader>
          <div className="flex items-start justify-between gap-2">
            <CardTitle className="group-hover:text-accent transition-colors line-clamp-1">
              {tour.name}
            </CardTitle>
            <Badge variant={STATUS_VARIANT[tour.status]} className="shrink-0">
              {STATUS_LABEL[tour.status]}
            </Badge>
          </div>
          <CardDescription className="flex items-center gap-1.5">
            <Music2 className="h-3.5 w-3.5 shrink-0" />
            {tour.artist}
          </CardDescription>
        </CardHeader>

        <CardContent>
          <div className="flex items-center gap-1.5 text-sm text-text-secondary">
            <Calendar className="h-3.5 w-3.5 shrink-0 text-text-muted" />
            <span>{formatDate(tour.start_date)}</span>
            <span className="text-text-muted">–</span>
            <span>{formatDate(tour.end_date)}</span>
          </div>
        </CardContent>

        <CardFooter>
          <span className="text-xs text-text-muted">
            {tour.show_count === 0
              ? 'Noch keine Shows'
              : `${tour.show_count} ${tour.show_count === 1 ? 'Show' : 'Shows'}`}
          </span>
        </CardFooter>
      </Card>
    </Link>
  );
}

function EmptyState({ onNew }: { onNew: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 gap-4">
      <div className="rounded-full bg-bg-elevated border border-border-subtle p-6">
        <Music2 className="h-10 w-10 text-text-muted" />
      </div>
      <div className="text-center">
        <h2 className="text-lg font-semibold text-text-primary">Noch keine Touren</h2>
        <p className="text-sm text-text-muted mt-1">
          Erstelle deine erste Tour und starte die KI-gestützte Route-Planung.
        </p>
      </div>
      <Button onClick={onNew}>
        <Plus className="h-4 w-4" />
        Erste Tour erstellen
      </Button>
    </div>
  );
}

export default function ToursPage() {
  const router = useRouter();
  const { data, isLoading, isError } = useTours();
  const [dialogOpen, setDialogOpen] = useState(false);

  const tours = data?.items ?? [];

  function handleCreated(tourId: string) {
    router.push(`/tours/${tourId}`);
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <header className="border-b border-border-subtle px-8 py-5 flex items-center justify-between shrink-0">
        <div>
          <h1 className="text-xl font-bold text-text-primary">Touren</h1>
          <p className="text-sm text-text-muted mt-0.5">
            {tours.length === 0
              ? 'Keine Touren vorhanden'
              : `${tours.length} ${tours.length === 1 ? 'Tour' : 'Touren'}`}
          </p>
        </div>
        <Button onClick={() => setDialogOpen(true)}>
          <Plus className="h-4 w-4" />
          Neue Tour
        </Button>
      </header>

      {/* Content */}
      <main className="flex-1 overflow-y-auto px-8 py-6">
        {isLoading && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-44 rounded-lg bg-bg-elevated animate-pulse" />
            ))}
          </div>
        )}

        {isError && (
          <div className="text-sm text-danger text-center py-12">
            Fehler beim Laden der Touren. Bitte Seite neu laden.
          </div>
        )}

        {!isLoading && !isError && tours.length === 0 && (
          <EmptyState onNew={() => setDialogOpen(true)} />
        )}

        {!isLoading && !isError && tours.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {tours.map((tour) => (
              <TourCard key={tour.id} tour={tour} />
            ))}
          </div>
        )}
      </main>

      <TourCreateDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        onCreated={handleCreated}
      />
    </div>
  );
}
