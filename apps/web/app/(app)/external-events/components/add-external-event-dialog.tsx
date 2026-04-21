'use client';

import { useState, type FormEvent } from 'react';
import { Loader2, MapPin } from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import { useCreateExternalEvent } from '@/hooks/useExternalEvents';
import type { ExternalEventCreate, ExternalEventType } from '../types';

// -------------------------------------------------------------------------
// Formular-State
// -------------------------------------------------------------------------
interface FormState {
  name: string;
  type: ExternalEventType | '';
  date: string;
  city: string;
  lat: string;
  lng: string;
  gae: string;
  gae_currency: string;
  rating: number;
  notes: string;
  url: string;
}

const EMPTY_FORM: FormState = {
  name: '',
  type: '',
  date: '',
  city: '',
  lat: '',
  lng: '',
  gae: '',
  gae_currency: 'EUR',
  rating: 5,
  notes: '',
  url: '',
};

const TYPE_OPTIONS: { value: ExternalEventType; label: string }[] = [
  { value: 'festival', label: 'Festival' },
  { value: 'guest_appearance', label: 'Gastauftritt' },
  { value: 'private_show', label: 'Blockiert' },
  { value: 'other', label: 'Sonstiges' },
];

const INPUT_BASE = cn(
  'w-full h-10 rounded-md border border-border-default bg-bg-elevated px-3 text-sm text-text-primary',
  'placeholder:text-text-muted',
  'focus:outline-none focus:ring-2 focus:ring-accent focus:ring-offset-2 focus:ring-offset-bg-base',
);

// -------------------------------------------------------------------------
// Nominatim-Geocoding (openstreetmap, kein API-Key nötig)
// -------------------------------------------------------------------------
async function geocodeCity(city: string): Promise<{ lat: number; lng: number } | null> {
  try {
    const url = `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(city)}&format=json&limit=1`;
    const res = await fetch(url, {
      headers: { 'Accept-Language': 'de', 'User-Agent': 'ToringClient/0.1' },
    });
    const data = (await res.json()) as Array<{ lat: string; lon: string }>;
    if (!data.length) return null;
    return { lat: parseFloat(data[0].lat), lng: parseFloat(data[0].lon) };
  } catch {
    return null;
  }
}

// -------------------------------------------------------------------------
// Props
// -------------------------------------------------------------------------
export interface AddExternalEventDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function AddExternalEventDialog({ open, onOpenChange }: AddExternalEventDialogProps) {
  const [form, setForm] = useState<FormState>(EMPTY_FORM);
  const [geocoding, setGeocoding] = useState(false);
  const [geocodeError, setGeocodeError] = useState('');

  const { mutateAsync: createEvent, isPending } = useCreateExternalEvent();

  function setField<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  async function handleGeocode() {
    if (!form.city.trim()) {
      setGeocodeError('Bitte zuerst eine Stadt eingeben.');
      return;
    }
    setGeocodeError('');
    setGeocoding(true);
    const result = await geocodeCity(form.city);
    setGeocoding(false);
    if (result) {
      setForm((prev) => ({
        ...prev,
        lat: result.lat.toFixed(6),
        lng: result.lng.toFixed(6),
      }));
    } else {
      setGeocodeError('Stadt nicht gefunden. Koordinaten bitte manuell eingeben.');
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!form.name.trim() || !form.type || !form.date) return;

    const payload: ExternalEventCreate = {
      name: form.name.trim(),
      type: form.type as ExternalEventType,
      date: form.date,
      city: form.city.trim() || undefined,
      lat: form.lat ? parseFloat(form.lat) : undefined,
      lng: form.lng ? parseFloat(form.lng) : undefined,
      gae: form.gae ? parseFloat(form.gae) : undefined,
      gae_currency: form.gae_currency || 'EUR',
      rating: form.rating,
      notes: form.notes.trim() || undefined,
    };

    await createEvent(payload);
    setForm(EMPTY_FORM);
    onOpenChange(false);
  }

  function handleClose() {
    setForm(EMPTY_FORM);
    setGeocodeError('');
    onOpenChange(false);
  }

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Externen Date hinzufügen</DialogTitle>
          <DialogDescription>Festival, Gastauftritt oder Blockierung erfassen.</DialogDescription>
        </DialogHeader>

        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4 mt-2">
          {/* Name */}
          <div>
            <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="ee-name">
              Titel <span className="text-danger">*</span>
            </label>
            <input
              id="ee-name"
              type="text"
              required
              value={form.name}
              onChange={(e) => setField('name', e.target.value)}
              placeholder="z.B. Rock am Ring 2026"
              className={INPUT_BASE}
            />
          </div>

          {/* Typ + Datum */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="ee-type">
                Typ <span className="text-danger">*</span>
              </label>
              <select
                id="ee-type"
                required
                value={form.type}
                onChange={(e) => setField('type', e.target.value as ExternalEventType | '')}
                className={cn(INPUT_BASE, 'cursor-pointer')}
              >
                <option value="" disabled>
                  Typ wählen…
                </option>
                {TYPE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="ee-date">
                Datum <span className="text-danger">*</span>
              </label>
              <input
                id="ee-date"
                type="date"
                required
                value={form.date}
                onChange={(e) => setField('date', e.target.value)}
                className={cn(INPUT_BASE, '[color-scheme:dark]')}
              />
            </div>
          </div>

          {/* Stadt + Geocode */}
          <div>
            <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="ee-city">
              Stadt
            </label>
            <div className="flex gap-2">
              <input
                id="ee-city"
                type="text"
                value={form.city}
                onChange={(e) => setField('city', e.target.value)}
                placeholder="z.B. Nürburg"
                className={cn(INPUT_BASE, 'flex-1')}
              />
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => void handleGeocode()}
                disabled={geocoding}
                className="shrink-0 gap-1"
              >
                {geocoding ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <MapPin className="h-3.5 w-3.5" />
                )}
                Koordinaten suchen
              </Button>
            </div>
            {geocodeError && (
              <p className="text-xs text-danger mt-1">{geocodeError}</p>
            )}
            {(form.lat || form.lng) && (
              <p className="text-xs text-success mt-1">
                ✓ {form.lat}, {form.lng}
              </p>
            )}
          </div>

          {/* GAE */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="ee-gae">
                GAE (optional)
              </label>
              <input
                id="ee-gae"
                type="number"
                min="0"
                step="50"
                value={form.gae}
                onChange={(e) => setField('gae', e.target.value)}
                placeholder="0"
                className={INPUT_BASE}
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="ee-currency">
                Währung
              </label>
              <select
                id="ee-currency"
                value={form.gae_currency}
                onChange={(e) => setField('gae_currency', e.target.value)}
                className={cn(INPUT_BASE, 'cursor-pointer')}
              >
                <option value="EUR">EUR</option>
                <option value="USD">USD</option>
                <option value="GBP">GBP</option>
                <option value="CHF">CHF</option>
              </select>
            </div>
          </div>

          {/* Rating Slider */}
          <div>
            <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="ee-rating">
              Bewertung:{' '}
              <span className="text-accent font-bold">{form.rating}</span>
              <span className="text-text-muted"> / 10</span>
            </label>
            <input
              id="ee-rating"
              type="range"
              min="1"
              max="10"
              step="1"
              value={form.rating}
              onChange={(e) => setField('rating', parseInt(e.target.value, 10))}
              className="w-full accent-[#FFC233] h-2 cursor-pointer"
            />
            <div className="flex justify-between text-xs text-text-muted mt-1">
              <span>1 — Niedrig</span>
              <span>10 — Top</span>
            </div>
          </div>

          {/* Notizen */}
          <div>
            <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="ee-notes">
              Notizen (optional)
            </label>
            <textarea
              id="ee-notes"
              rows={3}
              value={form.notes}
              onChange={(e) => setField('notes', e.target.value)}
              placeholder="Interne Anmerkungen…"
              className={cn(
                INPUT_BASE,
                'h-auto py-2 resize-none',
              )}
            />
          </div>

          {/* URL */}
          <div>
            <label className="block text-sm font-medium text-text-secondary mb-1.5" htmlFor="ee-url">
              URL (optional)
            </label>
            <input
              id="ee-url"
              type="url"
              value={form.url}
              onChange={(e) => setField('url', e.target.value)}
              placeholder="https://…"
              className={INPUT_BASE}
            />
          </div>

          <DialogFooter>
            <Button type="button" variant="secondary" onClick={handleClose} disabled={isPending}>
              Abbrechen
            </Button>
            <Button
              type="submit"
              disabled={isPending || !form.name.trim() || !form.type || !form.date}
            >
              {isPending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Speichern…
                </>
              ) : (
                'Hinzufügen'
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
