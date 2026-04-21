/**
 * Format-Helpers mit deutscher Locale (de-DE).
 * Zentrale Stelle für Währungen, Datums-, Distanz- und Dauer-Formatierung.
 */

const DE_LOCALE = 'de-DE';

export type SupportedCurrency = 'EUR' | 'CHF';

export function formatCurrency(value: number, currency: SupportedCurrency = 'EUR'): string {
  return new Intl.NumberFormat(DE_LOCALE, {
    style: 'currency',
    currency,
    maximumFractionDigits: 2,
  }).format(value);
}

function toDate(date: Date | string): Date {
  return date instanceof Date ? date : new Date(date);
}

export function formatDate(date: Date | string): string {
  const d = toDate(date);
  // Beispiel: "Mo., 15. Mai 2026"
  return new Intl.DateTimeFormat(DE_LOCALE, {
    weekday: 'short',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(d);
}

export function formatTime(date: Date | string): string {
  const d = toDate(date);
  // Beispiel: "20:30"
  return new Intl.DateTimeFormat(DE_LOCALE, {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(d);
}

export function formatDistance(meters: number): string {
  if (!Number.isFinite(meters) || meters < 0) return '–';
  if (meters >= 1000) {
    const km = meters / 1000;
    // Distanzen in km werden kaufmännisch gerundet dargestellt
    const rounded = km >= 10 ? Math.round(km) : Math.round(km * 10) / 10;
    return `${new Intl.NumberFormat(DE_LOCALE).format(rounded)} km`;
  }
  return `${Math.round(meters)} m`;
}

export function formatDuration(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '–';
  const totalMinutes = Math.round(seconds / 60);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours === 0) return `${minutes}min`;
  if (minutes === 0) return `${hours}h`;
  return `${hours}h ${minutes}min`;
}
