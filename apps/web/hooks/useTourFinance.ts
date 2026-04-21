'use client';

import { useMemo } from 'react';
import type { ShowRead } from './useTour';

// ─── Typen ───────────────────────────────────────────────────────────────────

export interface ShowFinanceDetail {
  showId: string;
  city: string | null;
  venueName: string | null;
  date: string;
  fee: number;
  expenses: number;
  balance: number;
  isProfit: boolean;
  ticketSales: number | null;
  ticketPrice: number | null;
}

export interface TourFinanceSummary {
  totalFee: number;
  totalExpenses: number;
  totalBalance: number;
  /** Anzahl Shows mit positivem Saldo */
  showsProfit: number;
  /** Anzahl Shows mit negativem Saldo */
  showsLoss: number;
  breakEvenShows: ShowFinanceDetail[];
}

// ─── Hilfsfunktionen ─────────────────────────────────────────────────────────

/**
 * Versucht, die Ausgaben einer Show aus dem deal_snapshot zu extrahieren.
 * Unterstützte Felder: total_expenses, expenses, costs, gesamtkosten
 */
function extractExpenses(show: ShowRead): number {
  if (!show.deal_snapshot) return 0;
  const snap = show.deal_snapshot;

  for (const key of ['total_expenses', 'expenses', 'costs', 'gesamtkosten']) {
    const val = snap[key];
    if (typeof val === 'number' && Number.isFinite(val) && val >= 0) {
      return val;
    }
  }
  return 0;
}

function extractFee(show: ShowRead): number {
  if (show.expected_revenue != null && Number.isFinite(show.expected_revenue)) {
    return show.expected_revenue;
  }
  // Deal-Snapshot-Fallback: fee, gage, guarantee
  if (show.deal_snapshot) {
    for (const key of ['fee', 'gage', 'guarantee', 'einnahmen']) {
      const val = show.deal_snapshot[key];
      if (typeof val === 'number' && Number.isFinite(val) && val >= 0) {
        return val;
      }
    }
  }
  return 0;
}

// ─── Reine Berechnungsfunktion (exportiert für Tests) ────────────────────────

export function calcTourFinance(shows: ShowRead[]): TourFinanceSummary {
  const activeShows = shows.filter((s) => !s.is_off_day && s.status !== 'cancelled');

  const details: ShowFinanceDetail[] = activeShows.map((show) => {
    const fee = extractFee(show);
    const expenses = extractExpenses(show);
    const balance = fee - expenses;

    return {
      showId: show.id,
      city: show.city ?? null,
      venueName: show.venue_name ?? null,
      date: show.date,
      fee,
      expenses,
      balance,
      isProfit: balance >= 0,
      ticketSales: show.expected_ticket_sales ?? null,
      ticketPrice: show.ticket_price ?? null,
    };
  });

  const totalFee = details.reduce((sum, d) => sum + d.fee, 0);
  const totalExpenses = details.reduce((sum, d) => sum + d.expenses, 0);
  const totalBalance = totalFee - totalExpenses;
  const showsProfit = details.filter((d) => d.isProfit).length;
  const showsLoss = details.filter((d) => !d.isProfit).length;

  return {
    totalFee,
    totalExpenses,
    totalBalance,
    showsProfit,
    showsLoss,
    breakEvenShows: details,
  };
}

/**
 * Break-Even-Berechnung: Wie viele Tickets müssen verkauft werden,
 * um die Gesamtausgaben zu decken?
 * Formel: break_even_tickets = total_expenses / ticket_price_eur
 */
export function calcBreakEven(totalExpenses: number, ticketPriceEur: number): number | null {
  if (ticketPriceEur <= 0 || !Number.isFinite(ticketPriceEur)) return null;
  return Math.ceil(totalExpenses / ticketPriceEur);
}

// ─── Hook ────────────────────────────────────────────────────────────────────

/**
 * Berechnet alle Finance-Metriken clientseitig aus den Show-Daten.
 * Kein separater API-Call.
 */
export function useTourFinance(shows: ShowRead[]): TourFinanceSummary {
  return useMemo(() => calcTourFinance(shows), [shows]);
}
