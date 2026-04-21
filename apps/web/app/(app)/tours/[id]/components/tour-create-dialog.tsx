'use client';

import { useState } from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useCreateTour, type TourGoal, type TransportMode } from '@/hooks/useTour';

interface TourCreateDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreated?: (tourId: string) => void;
}

const GOAL_OPTIONS: { value: TourGoal; label: string }[] = [
  { value: 'max_revenue', label: 'Maximaler Umsatz' },
  { value: 'max_utilization', label: 'Maximale Auslastung' },
  { value: 'min_distance', label: 'Minimale Fahrtstrecke' },
  { value: 'promo_focus', label: 'Promo-Fokus' },
];

export function TourCreateDialog({ open, onOpenChange, onCreated }: TourCreateDialogProps) {
  const [name, setName] = useState('');
  const [artist, setArtist] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [goal, setGoal] = useState<TourGoal>('max_revenue');
  const [transportMode] = useState<TransportMode>('sprinter');

  const createTour = useCreateTour();

  function resetForm() {
    setName('');
    setArtist('');
    setStartDate('');
    setEndDate('');
    setGoal('max_revenue');
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!name || !artist || !startDate || !endDate) return;

    try {
      const tour = await createTour.mutateAsync({
        name,
        artist,
        start_date: startDate,
        end_date: endDate,
        transport_mode: transportMode,
        goal,
      });
      resetForm();
      onOpenChange(false);
      onCreated?.(tour.id);
    } catch {
      // Fehler wird im Button-State angezeigt
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Neue Tour erstellen</DialogTitle>
          <DialogDescription>
            Lege eine neue Tour an. Parameter und Shows kannst du danach im Detail-View konfigurieren.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4 mt-2">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="tour-name">Tour-Name</Label>
              <Input
                id="tour-name"
                placeholder="z.B. Herbsttour 2026"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="tour-artist">Artist / Band</Label>
              <Input
                id="tour-artist"
                placeholder="z.B. Max Mustermann"
                value={artist}
                onChange={(e) => setArtist(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <Label htmlFor="tour-start">Startdatum</Label>
              <Input
                id="tour-start"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                required
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="tour-end">Enddatum</Label>
              <Input
                id="tour-end"
                type="date"
                value={endDate}
                min={startDate}
                onChange={(e) => setEndDate(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="space-y-2">
            <Label>Hauptziel</Label>
            <div className="grid grid-cols-2 gap-2">
              {GOAL_OPTIONS.map((opt) => (
                <label
                  key={opt.value}
                  className={`flex items-center gap-2 rounded-md border px-3 py-2 text-sm cursor-pointer transition-colors ${
                    goal === opt.value
                      ? 'border-accent bg-accent-muted/20 text-accent'
                      : 'border-border-default text-text-secondary hover:bg-bg-overlay'
                  }`}
                >
                  <input
                    type="radio"
                    name="goal"
                    value={opt.value}
                    checked={goal === opt.value}
                    onChange={() => setGoal(opt.value)}
                    className="sr-only"
                  />
                  {opt.label}
                </label>
              ))}
            </div>
          </div>

          {createTour.isError && (
            <p className="text-sm text-danger">
              Fehler beim Erstellen der Tour. Bitte erneut versuchen.
            </p>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="secondary"
              onClick={() => { resetForm(); onOpenChange(false); }}
            >
              Abbrechen
            </Button>
            <Button type="submit" disabled={createTour.isPending}>
              {createTour.isPending ? 'Wird erstellt…' : 'Tour erstellen'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
