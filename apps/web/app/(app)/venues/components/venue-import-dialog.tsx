'use client';

import { useCallback, useRef, useState } from 'react';
import { Upload, X, AlertCircle, CheckCircle2, ChevronDown, ChevronUp } from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Table, THead, TBody, Th, Td, Tr } from '@/components/ui/table';
import { type VenueImportResult, useImportVenues } from '@/hooks/useVenues';
import { toast } from '@/components/ui/toast';
import { cn } from '@/lib/utils';

// ─── Typen ────────────────────────────────────────────────────────────────────

const ACCEPTED_TYPES = [
  'text/csv',
  'application/vnd.ms-excel',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
];
const ACCEPTED_EXTENSIONS = '.csv,.xlsx,.xls';

function isAcceptedFile(file: File): boolean {
  return (
    ACCEPTED_TYPES.includes(file.type) ||
    file.name.endsWith('.csv') ||
    file.name.endsWith('.xlsx') ||
    file.name.endsWith('.xls')
  );
}

// ─── Fehler-Liste ─────────────────────────────────────────────────────────────

function ErrorList({ errors }: { errors: VenueImportResult['errors'] }) {
  const [expanded, setExpanded] = useState(false);
  const shown = expanded ? errors : errors.slice(0, 3);

  return (
    <div className="rounded-md border border-danger/30 bg-danger/5 overflow-hidden">
      <div className="px-3 py-2 flex items-center gap-2 border-b border-danger/20">
        <AlertCircle className="h-4 w-4 text-danger shrink-0" />
        <span className="text-sm font-medium text-danger">{errors.length} Fehler</span>
      </div>
      <div className="divide-y divide-danger/10">
        {shown.map((err) => (
          <div key={err.row_number} className="px-3 py-2 text-xs">
            <span className="text-text-muted mr-2">Zeile {err.row_number}:</span>
            <span className="text-text-secondary">{err.reason}</span>
          </div>
        ))}
      </div>
      {errors.length > 3 && (
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="w-full px-3 py-2 flex items-center justify-center gap-1 text-xs text-text-muted hover:text-text-secondary transition-colors border-t border-danger/20"
        >
          {expanded ? (
            <>
              <ChevronUp className="h-3 w-3" />
              Weniger anzeigen
            </>
          ) : (
            <>
              <ChevronDown className="h-3 w-3" />
              {errors.length - 3} weitere Fehler anzeigen
            </>
          )}
        </button>
      )}
    </div>
  );
}

// ─── Preview-Tabelle ──────────────────────────────────────────────────────────

interface PreviewRow {
  name: string;
  city: string;
  capacity?: number | null;
}

function PreviewTable({ rows }: { rows: PreviewRow[] }) {
  return (
    <div className="rounded-md border border-border-default overflow-hidden max-h-56 overflow-y-auto">
      <Table>
        <THead>
          <Tr>
            <Th>Name</Th>
            <Th>Stadt</Th>
            <Th className="text-right">Kapazität</Th>
          </Tr>
        </THead>
        <TBody>
          {rows.map((row, i) => (
            <Tr key={i}>
              <Td className="font-medium text-sm py-2">{row.name}</Td>
              <Td className="text-text-secondary text-sm py-2">{row.city}</Td>
              <Td className="text-right tabular-nums text-text-secondary text-sm py-2">
                {row.capacity != null ? row.capacity.toLocaleString('de-DE') : '—'}
              </Td>
            </Tr>
          ))}
        </TBody>
      </Table>
    </div>
  );
}

// ─── Drop-Zone ────────────────────────────────────────────────────────────────

interface DropZoneProps {
  file: File | null;
  onFile: (file: File) => void;
  onClear: () => void;
  disabled?: boolean;
}

function DropZone({ file, onFile, onClear, disabled = false }: DropZoneProps) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setDragging(false);
      if (disabled) return;
      const dropped = e.dataTransfer.files[0];
      if (dropped && isAcceptedFile(dropped)) {
        onFile(dropped);
      } else {
        toast.error('Falsches Dateiformat', 'Bitte eine CSV- oder XLSX-Datei hochladen.');
      }
    },
    [disabled, onFile],
  );

  function handleChange(e: React.ChangeEvent<HTMLInputElement>) {
    const picked = e.target.files?.[0];
    if (picked && isAcceptedFile(picked)) {
      onFile(picked);
    }
    // Input zurücksetzen damit dieselbe Datei erneut gewählt werden kann
    e.target.value = '';
  }

  if (file) {
    return (
      <div className="flex items-center gap-3 rounded-lg border border-border-default bg-bg-overlay px-4 py-3">
        <Upload className="h-5 w-5 text-accent shrink-0" />
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-text-primary truncate">{file.name}</p>
          <p className="text-xs text-text-muted">
            {(file.size / 1024).toFixed(1)} KB
          </p>
        </div>
        {!disabled && (
          <button
            type="button"
            onClick={onClear}
            aria-label="Datei entfernen"
            className="text-text-muted hover:text-text-primary transition-colors"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>
    );
  }

  return (
    <div
      role="button"
      tabIndex={0}
      aria-label="Datei auswählen oder hier ablegen"
      onDragOver={(e) => { e.preventDefault(); if (!disabled) setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      onClick={() => !disabled && inputRef.current?.click()}
      onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') inputRef.current?.click(); }}
      className={cn(
        'flex flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed px-6 py-10 transition-colors cursor-pointer',
        dragging
          ? 'border-accent bg-accent/5'
          : 'border-border-default bg-bg-overlay/40 hover:border-accent/50 hover:bg-bg-overlay',
        disabled && 'opacity-50 pointer-events-none',
      )}
    >
      <Upload className={cn('h-8 w-8', dragging ? 'text-accent' : 'text-text-muted')} />
      <div className="text-center">
        <p className="text-sm font-medium text-text-primary">
          Datei hier ablegen oder klicken
        </p>
        <p className="text-xs text-text-muted mt-1">CSV oder XLSX, max. 10 MB</p>
      </div>
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_EXTENSIONS}
        className="hidden"
        onChange={handleChange}
        disabled={disabled}
      />
    </div>
  );
}

// ─── Ergebnis-Anzeige ─────────────────────────────────────────────────────────

function ImportResult({ result }: { result: VenueImportResult }) {
  return (
    <div className="space-y-3">
      <div className="grid grid-cols-3 gap-3">
        <div className="rounded-md border border-border-default bg-bg-overlay px-3 py-3 text-center">
          <div className="text-2xl font-semibold tabular-nums text-text-primary">
            {result.total_rows}
          </div>
          <div className="text-xs text-text-muted mt-0.5">Gesamt</div>
        </div>
        <div className="rounded-md border border-success/30 bg-success/5 px-3 py-3 text-center">
          <div className="text-2xl font-semibold tabular-nums text-success">
            {result.imported}
          </div>
          <div className="text-xs text-text-muted mt-0.5">
            {result.dry_run ? 'Würden importiert' : 'Importiert'}
          </div>
        </div>
        <div
          className={cn(
            'rounded-md border px-3 py-3 text-center',
            result.failed > 0
              ? 'border-danger/30 bg-danger/5'
              : 'border-border-default bg-bg-overlay',
          )}
        >
          <div
            className={cn(
              'text-2xl font-semibold tabular-nums',
              result.failed > 0 ? 'text-danger' : 'text-text-muted',
            )}
          >
            {result.failed}
          </div>
          <div className="text-xs text-text-muted mt-0.5">Fehler</div>
        </div>
      </div>

      {result.dry_run && (
        <div className="flex items-center gap-2 text-sm text-text-secondary bg-bg-overlay rounded-md px-3 py-2 border border-border-subtle">
          <CheckCircle2 className="h-4 w-4 text-success shrink-0" />
          Vorschau — noch keine Daten gespeichert.
        </div>
      )}

      {result.errors.length > 0 && <ErrorList errors={result.errors} />}
    </div>
  );
}

// ─── Haupt-Komponente ─────────────────────────────────────────────────────────

export interface VenueImportDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function VenueImportDialog({ open, onOpenChange }: VenueImportDialogProps) {
  const [file, setFile] = useState<File | null>(null);
  const [dryRun, setDryRun] = useState(true);
  const [result, setResult] = useState<VenueImportResult | null>(null);
  const [phase, setPhase] = useState<'idle' | 'uploading' | 'done'>('idle');

  const { mutateAsync } = useImportVenues();

  function reset() {
    setFile(null);
    setDryRun(true);
    setResult(null);
    setPhase('idle');
  }

  function handleClose() {
    if (phase !== 'uploading') {
      reset();
      onOpenChange(false);
    }
  }

  async function handleImport() {
    if (!file) return;
    setPhase('uploading');
    try {
      const res = await mutateAsync({ file, dryRun });
      setResult(res);
      setPhase('done');
      if (!dryRun && res.imported > 0) {
        toast.success(
          'Import abgeschlossen',
          `${res.imported} Venue${res.imported !== 1 ? 's' : ''} importiert.`,
        );
      }
    } catch {
      toast.error('Import fehlgeschlagen', 'Datei konnte nicht verarbeitet werden.');
      setPhase('idle');
    }
  }

  const canImport = file !== null && phase === 'idle';
  const showDryRunToggle = phase === 'idle' || (phase === 'done' && result?.dry_run);

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Venues importieren</DialogTitle>
          <DialogDescription>
            Lade eine CSV- oder XLSX-Datei hoch, um mehrere Venues auf einmal anzulegen.
            Aktiviere „Vorschau" um zuerst eine Trockenübung durchzuführen.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 mt-2">
          {/* Drop-Zone */}
          <DropZone
            file={file}
            onFile={setFile}
            onClear={() => { setFile(null); setResult(null); setPhase('idle'); }}
            disabled={phase === 'uploading' || phase === 'done'}
          />

          {/* Lade-Fortschrittsanzeige */}
          {phase === 'uploading' && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs text-text-muted">
                <span>Datei wird verarbeitet…</span>
                <span className="animate-pulse">●●●</span>
              </div>
              <div className="h-1.5 rounded-full bg-bg-overlay overflow-hidden">
                <div className="h-full bg-accent rounded-full animate-pulse w-3/4" />
              </div>
            </div>
          )}

          {/* Dry-Run-Checkbox */}
          {showDryRunToggle && (
            <label className="flex items-center gap-3 cursor-pointer select-none">
              <div
                role="checkbox"
                aria-checked={dryRun}
                tabIndex={0}
                onKeyDown={(e) => { if (e.key === ' ') setDryRun((v) => !v); }}
                onClick={() => setDryRun((v) => !v)}
                className={cn(
                  'h-5 w-5 rounded border-2 flex items-center justify-center transition-colors shrink-0',
                  dryRun
                    ? 'bg-accent border-accent'
                    : 'bg-bg-overlay border-border-default hover:border-accent/50',
                )}
              >
                {dryRun && (
                  <svg viewBox="0 0 12 10" className="h-3 w-3 fill-bg-base" aria-hidden="true">
                    <path d="M1 5l3.5 3.5L11 1" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" />
                  </svg>
                )}
              </div>
              <div>
                <span className="text-sm font-medium text-text-primary">Vorschau vor dem Import</span>
                <p className="text-xs text-text-muted">
                  Zeigt an, was importiert werden würde — ohne Daten zu speichern.
                </p>
              </div>
            </label>
          )}

          {/* Vorschau-Tabelle bei Dry-Run-Ergebnis */}
          {result?.dry_run && result.imported > 0 && (
            <div className="space-y-2">
              <p className="text-xs text-text-muted">
                Vorschau ({result.imported} Einträge):
              </p>
              <PreviewTable
                rows={[]}
              />
              <p className="text-xs text-text-muted italic">
                Vollständige Vorschau-Daten werden nach API-Erweiterung verfügbar sein.
              </p>
            </div>
          )}

          {/* Ergebnis */}
          {result && phase === 'done' && <ImportResult result={result} />}
        </div>

        <DialogFooter className="mt-2">
          <Button variant="secondary" onClick={handleClose} disabled={phase === 'uploading'}>
            {phase === 'done' ? 'Schließen' : 'Abbrechen'}
          </Button>

          {phase === 'done' && result?.dry_run ? (
            <Button
              onClick={() => {
                setResult(null);
                setDryRun(false);
                setPhase('idle');
              }}
            >
              Jetzt importieren
            </Button>
          ) : phase !== 'done' ? (
            <Button onClick={handleImport} disabled={!canImport}>
              <Upload className="h-4 w-4" />
              {dryRun ? 'Vorschau starten' : 'Importieren'}
            </Button>
          ) : null}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
