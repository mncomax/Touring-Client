'use client';

import { useState, useRef, useCallback } from 'react';
import { Upload, ChevronDown, ChevronUp, FileText, X, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

// ─── Typen ───────────────────────────────────────────────────────────────────

export interface CityTicketSales {
  city: string;
  sales: number;
  /** Mapped Show-ID aus der Tour (falls City-Matching erfolgreich) */
  matchedShowId: string | null;
}

interface ParsedRow {
  [key: string]: string;
}

// ─── CSV-Parser (kein externes Package) ──────────────────────────────────────

function parseCsv(text: string): ParsedRow[] {
  const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length < 2) return [];

  // Trennzeichen automatisch erkennen: Semikolon häufig in deutschen Exporten
  const delimiter = lines[0].includes(';') ? ';' : ',';

  const headers = lines[0].split(delimiter).map((h) => h.trim().replace(/^"|"$/g, ''));
  return lines.slice(1).map((line) => {
    const values = line.split(delimiter).map((v) => v.trim().replace(/^"|"$/g, ''));
    return Object.fromEntries(headers.map((h, i) => [h, values[i] ?? '']));
  });
}

/** Normalisiert Städtenamen für unscharfes Matching (Kleinschreibung, Sonderzeichen). */
function normalizeCity(name: string): string {
  return name
    .toLowerCase()
    .replace(/ä/g, 'ae')
    .replace(/ö/g, 'oe')
    .replace(/ü/g, 'ue')
    .replace(/ß/g, 'ss')
    .replace(/[^a-z0-9]/g, '');
}

// ─── Show-City-Map-Prop ───────────────────────────────────────────────────────

interface ShowCityEntry {
  id: string;
  city: string | null;
}

// ─── Haupt-Komponente ─────────────────────────────────────────────────────────

interface TicketSalesUploadProps {
  /** Shows der aktuellen Tour für das City-Matching */
  shows: ShowCityEntry[];
  /** Callback wenn neue Ticket-Daten verfügbar sind (nur lokaler State) */
  onSalesUpdate?: (sales: CityTicketSales[]) => void;
}

/**
 * Kollabierbares Upload-Panel für CSV-Ticket-Verkaufsberichte.
 * Rein client-seitiger State — kein Backend-Endpoint in V1.
 */
export function TicketSalesUpload({ shows, onSalesUpdate }: TicketSalesUploadProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [fileName, setFileName] = useState<string | null>(null);
  const [headers, setHeaders] = useState<string[]>([]);
  const [rows, setRows] = useState<ParsedRow[]>([]);
  const [cityColumn, setCityColumn] = useState<string>('');
  const [salesColumn, setSalesColumn] = useState<string>('');
  const [parsedSales, setParsedSales] = useState<CityTicketSales[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  function reset() {
    setFileName(null);
    setHeaders([]);
    setRows([]);
    setCityColumn('');
    setSalesColumn('');
    setParsedSales(null);
    setError(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  }

  function processFile(file: File) {
    setError(null);
    setParsedSales(null);

    if (!file.name.endsWith('.csv') && !file.name.endsWith('.txt')) {
      setError('Nur CSV-Dateien werden unterstützt (XLSX-Support folgt in V2).');
      return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
      const text = e.target?.result;
      if (typeof text !== 'string') return;

      const parsed = parseCsv(text);
      if (parsed.length === 0) {
        setError('Die Datei ist leer oder konnte nicht verarbeitet werden.');
        return;
      }

      const cols = Object.keys(parsed[0]);
      setFileName(file.name);
      setHeaders(cols);
      setRows(parsed);

      // Auto-Erkennung: Erste Spalte mit "stadt" / "city" als City-Spalte
      const autoCity = cols.find((c) =>
        /stadt|city|ort|location/i.test(c),
      );
      const autoSales = cols.find((c) =>
        /ticket|sales|verkauf|anzahl|quantity|qty/i.test(c),
      );
      if (autoCity) setCityColumn(autoCity);
      if (autoSales) setSalesColumn(autoSales);
    };
    reader.readAsText(file, 'utf-8');
  }

  function handleFileInput(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) processFile(file);
  }

  const handleDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setIsDragging(false);
      const file = e.dataTransfer.files[0];
      if (file) processFile(file);
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );

  function handleDragOver(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDragging(true);
  }

  function handleDragLeave() {
    setIsDragging(false);
  }

  function applyMapping() {
    if (!cityColumn || !salesColumn || rows.length === 0) return;

    // Aggregiere Tickets pro Stadt
    const aggregated = new Map<string, number>();
    for (const row of rows) {
      const city = (row[cityColumn] ?? '').trim();
      const rawSales = (row[salesColumn] ?? '').replace(/[^0-9]/g, '');
      const sales = parseInt(rawSales, 10);
      if (city && !Number.isNaN(sales)) {
        aggregated.set(city, (aggregated.get(city) ?? 0) + sales);
      }
    }

    // Matching mit Shows via Städtenamen
    const cityResult: CityTicketSales[] = Array.from(aggregated.entries()).map(
      ([city, sales]) => {
        const normalizedUpload = normalizeCity(city);
        const matched = shows.find(
          (s) => s.city != null && normalizeCity(s.city) === normalizedUpload,
        );
        return {
          city,
          sales,
          matchedShowId: matched?.id ?? null,
        };
      },
    );

    setParsedSales(cityResult);
    onSalesUpdate?.(cityResult);
  }

  const hasFile = fileName !== null;
  const canApply = hasFile && cityColumn && salesColumn;
  const matchedCount = parsedSales?.filter((s) => s.matchedShowId != null).length ?? 0;
  const totalCities = parsedSales?.length ?? 0;

  return (
    <div className="rounded-lg border border-border-subtle bg-bg-elevated">
      {/* Accordion-Header */}
      <button
        type="button"
        onClick={() => setIsOpen((v) => !v)}
        className="flex w-full items-center justify-between px-4 py-3 text-left transition-colors hover:bg-bg-overlay"
        aria-expanded={isOpen}
      >
        <div className="flex items-center gap-2 text-sm font-medium text-text-primary">
          <FileText className="h-4 w-4 text-text-muted" aria-hidden="true" />
          Ticket-Verkaufsbericht hochladen
          {parsedSales && (
            <span className="ml-2 rounded-full bg-success/20 px-2 py-0.5 text-xs text-success">
              {matchedCount}/{totalCities} Städte verknüpft
            </span>
          )}
        </div>
        {isOpen ? (
          <ChevronUp className="h-4 w-4 text-text-muted" aria-hidden="true" />
        ) : (
          <ChevronDown className="h-4 w-4 text-text-muted" aria-hidden="true" />
        )}
      </button>

      {/* Accordion-Body */}
      {isOpen && (
        <div className="border-t border-border-subtle p-4 space-y-4">
          {/* Drop-Zone */}
          {!hasFile ? (
            <div
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onClick={() => fileInputRef.current?.click()}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && fileInputRef.current?.click()}
              className={cn(
                'flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed py-8 transition-colors',
                isDragging
                  ? 'border-accent bg-accent-muted/10 text-accent'
                  : 'border-border-default text-text-muted hover:border-border-default hover:bg-bg-overlay',
              )}
            >
              <Upload className="h-6 w-6" aria-hidden="true" />
              <p className="text-sm font-medium">CSV hier ablegen oder klicken</p>
              <p className="text-xs">Ticket-Verkaufsbericht (.csv)</p>
              <input
                ref={fileInputRef}
                type="file"
                accept=".csv,.txt"
                onChange={handleFileInput}
                className="sr-only"
                aria-label="CSV-Datei auswählen"
              />
            </div>
          ) : (
            <div className="flex items-center justify-between rounded-lg border border-border-subtle bg-bg-overlay px-3 py-2">
              <div className="flex items-center gap-2 text-sm text-text-primary">
                <FileText className="h-4 w-4 text-text-muted" aria-hidden="true" />
                <span className="font-medium">{fileName}</span>
                <span className="text-text-muted">({rows.length} Zeilen)</span>
              </div>
              <button
                type="button"
                onClick={reset}
                className="text-text-muted transition-colors hover:text-danger"
                aria-label="Datei entfernen"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          {error && (
            <div className="flex items-center gap-2 rounded-md border border-danger/30 bg-danger/10 px-3 py-2 text-sm text-danger">
              <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
              {error}
            </div>
          )}

          {/* Spalten-Mapping */}
          {hasFile && headers.length > 0 && (
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <label htmlFor="city-col" className="text-xs font-medium text-text-secondary">
                  Stadtname-Spalte
                </label>
                <select
                  id="city-col"
                  value={cityColumn}
                  onChange={(e) => setCityColumn(e.target.value)}
                  className="w-full rounded-md border border-border-default bg-bg-overlay px-3 py-1.5 text-sm text-text-primary focus:outline-none focus:ring-1 focus:ring-accent"
                >
                  <option value="">— Spalte wählen —</option>
                  {headers.map((h) => (
                    <option key={h} value={h}>{h}</option>
                  ))}
                </select>
              </div>

              <div className="space-y-1">
                <label htmlFor="sales-col" className="text-xs font-medium text-text-secondary">
                  Verkaufszahlen-Spalte
                </label>
                <select
                  id="sales-col"
                  value={salesColumn}
                  onChange={(e) => setSalesColumn(e.target.value)}
                  className="w-full rounded-md border border-border-default bg-bg-overlay px-3 py-1.5 text-sm text-text-primary focus:outline-none focus:ring-1 focus:ring-accent"
                >
                  <option value="">— Spalte wählen —</option>
                  {headers.map((h) => (
                    <option key={h} value={h}>{h}</option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {canApply && (
            <Button size="sm" onClick={applyMapping} className="w-full sm:w-auto">
              Mapping anwenden
            </Button>
          )}

          {/* Ergebnis-Tabelle */}
          {parsedSales && parsedSales.length > 0 && (
            <div className="overflow-hidden rounded-lg border border-border-subtle">
              <table className="w-full text-sm">
                <thead className="bg-bg-overlay">
                  <tr>
                    <th className="px-3 py-2 text-left text-xs font-medium uppercase tracking-wide text-text-muted">
                      Stadt
                    </th>
                    <th className="px-3 py-2 text-right text-xs font-medium uppercase tracking-wide text-text-muted">
                      Tickets
                    </th>
                    <th className="px-3 py-2 text-left text-xs font-medium uppercase tracking-wide text-text-muted">
                      Show-Verknüpfung
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border-subtle">
                  {parsedSales.map((entry) => (
                    <tr key={entry.city} className="bg-bg-elevated">
                      <td className="px-3 py-2 font-medium text-text-primary">{entry.city}</td>
                      <td className="px-3 py-2 text-right tabular-nums text-text-primary">
                        {entry.sales.toLocaleString('de-DE')}
                      </td>
                      <td className="px-3 py-2">
                        {entry.matchedShowId ? (
                          <span className="text-xs text-success">✓ Verknüpft</span>
                        ) : (
                          <span className="text-xs text-text-muted">Keine Show gefunden</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
