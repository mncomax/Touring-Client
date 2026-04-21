'use client';

import { useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { ChevronLeft } from 'lucide-react';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { useTour } from '@/hooks/useTour';
import { ParameterPanel } from './components/parameter-panel';
import { ShowTimeline } from './components/show-timeline';
import { ShowDetailPanel } from './components/show-detail-panel';

/**
 * Tour-Detail-Seite.
 *
 * Desktop: 3-Pane-Grid (Parameter | Timeline | Detail), fr-basiert.
 * Mobile: Tab-basiert (gleiche Panes, gestapelt).
 */
export default function TourDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data: tour, isLoading } = useTour(id);
  const [selectedShowId, setSelectedShowId] = useState<string | null>(null);

  const tourName = tour?.name ?? (isLoading ? 'Lädt…' : 'Tour nicht gefunden');

  return (
    <div className="flex flex-col h-full overflow-hidden">
      {/* ── Top-Bar ─────────────────────────────────────────────────────── */}
      <header className="shrink-0 flex items-center gap-3 border-b border-border-subtle px-4 py-3 bg-bg-base">
        <Link
          href="/tours"
          className="flex items-center gap-1 text-sm text-text-muted hover:text-text-primary transition-colors"
        >
          <ChevronLeft className="h-4 w-4" />
          Touren
        </Link>
        <span className="text-border-subtle select-none">/</span>
        <h1 className="text-sm font-semibold text-text-primary truncate">{tourName}</h1>
      </header>

      {/* ── Desktop: 3-Pane-Grid ────────────────────────────────────────── */}
      <div className="hidden md:grid flex-1 overflow-hidden" style={{ gridTemplateColumns: '30% 40% 30%' }}>
        <ParameterPanel tourId={id} />
        <ShowTimeline
          tourId={id}
          selectedShowId={selectedShowId}
          onSelectShow={setSelectedShowId}
        />
        <ShowDetailPanel tourId={id} selectedShowId={selectedShowId} />
      </div>

      {/* ── Mobile: Tab-basiert ─────────────────────────────────────────── */}
      <div className="md:hidden flex-1 flex flex-col overflow-hidden">
        <Tabs defaultValue="timeline" className="flex flex-col flex-1 overflow-hidden">
          <div className="shrink-0 px-4 pt-3 pb-0 border-b border-border-subtle">
            <TabsList className="w-full grid grid-cols-3">
              <TabsTrigger value="parameter">Parameter</TabsTrigger>
              <TabsTrigger value="timeline">Timeline</TabsTrigger>
              <TabsTrigger value="details">Details</TabsTrigger>
            </TabsList>
          </div>

          <TabsContent value="parameter" className="flex-1 overflow-hidden mt-0">
            <div className="h-full overflow-hidden">
              <ParameterPanel tourId={id} />
            </div>
          </TabsContent>

          <TabsContent value="timeline" className="flex-1 overflow-hidden mt-0">
            <div className="h-full overflow-hidden">
              <ShowTimeline
                tourId={id}
                selectedShowId={selectedShowId}
                onSelectShow={(showId) => setSelectedShowId(showId)}
              />
            </div>
          </TabsContent>

          <TabsContent value="details" className="flex-1 overflow-hidden mt-0">
            <div className="h-full overflow-hidden">
              <ShowDetailPanel tourId={id} selectedShowId={selectedShowId} />
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
