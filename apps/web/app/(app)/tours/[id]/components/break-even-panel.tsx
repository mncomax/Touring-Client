'use client';

import { useState } from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { formatCurrency } from '@/lib/format';
import { calcBreakEven, type ShowFinanceDetail, type TourFinanceSummary } from '@/hooks/useTourFinance';
import { cn } from '@/lib/utils';

// ─── Balken-Visualisierung (pure CSS, kein Chart.js) ─────────────────────────

interface ShowBarProps {
  detail: ShowFinanceDetail;
}

function ShowBar({ detail }: ShowBarProps) {
  const maxVal = Math.max(detail.fee, detail.expenses, 1);
  const feePercent = Math.min((detail.fee / maxVal) * 100, 100);
  const expensePercent = Math.min((detail.expenses / maxVal) * 100, 100);
  const isProfit = detail.fee >= detail.expenses;

  return (
    <div className="flex items-center gap-3">
      {/* Show-Label */}
      <div className="w-28 shrink-0">
        <p className="truncate text-xs font-medium text-text-primary">
          {detail.city ?? 'Unbekannt'}
        </p>
        <p className="truncate text-[10px] text-text-muted">
          {new Date(detail.date).toLocaleDateString('de-DE', {
            day: '2-digit',
            month: 'short',
          })}
        </p>
      </div>

      {/* Balken-Container */}
      <div className="relative flex-1">
        {/* Fee-Balken (grün) */}
        <div className="h-5 w-full overflow-hidden rounded bg-bg-overlay">
          <div
            className="h-full rounded bg-success/30 transition-all duration-300"
            style={{ width: `${feePercent}%` }}
          />
        </div>

        {/* Expense-Marker (rot), absolut positioniert */}
        {detail.expenses > 0 && (
          <div
            className="absolute top-0 h-5 w-0.5 rounded bg-danger transition-all duration-300"
            style={{ left: `${expensePercent}%` }}
            title={`Ausgaben: ${formatCurrency(detail.expenses)}`}
          />
        )}
      </div>

      {/* Status-Icon + Saldo */}
      <div className="flex w-32 shrink-0 items-center justify-end gap-1.5">
        {isProfit ? (
          <CheckCircle2 className="h-4 w-4 shrink-0 text-success" aria-label="Gewinn" />
        ) : (
          <XCircle className="h-4 w-4 shrink-0 text-danger" aria-label="Verlust" />
        )}
        <span
          className={cn(
            'text-xs font-semibold tabular-nums',
            isProfit ? 'text-success' : 'text-danger',
          )}
        >
          {formatCurrency(detail.balance)}
        </span>
      </div>
    </div>
  );
}

// ─── Legende ─────────────────────────────────────────────────────────────────

function ChartLegend() {
  return (
    <div className="flex items-center gap-4 text-xs text-text-muted">
      <span className="flex items-center gap-1.5">
        <span className="inline-block h-3 w-6 rounded bg-success/30" />
        Fee (Einnahmen)
      </span>
      <span className="flex items-center gap-1.5">
        <span className="inline-block h-3 w-0.5 bg-danger" />
        Ausgaben-Marker
      </span>
    </div>
  );
}

// ─── Haupt-Panel ─────────────────────────────────────────────────────────────

interface BreakEvenPanelProps {
  finance: TourFinanceSummary;
}

/**
 * Break-Even-Panel für den Tour-Planner.
 * Zeigt pro Show einen CSS-Balken mit Fee vs. Ausgaben,
 * den Gesamt-Saldo und eine Break-Even-Ticket-Berechnung.
 */
export function BreakEvenPanel({ finance }: BreakEvenPanelProps) {
  const [ticketPrice, setTicketPrice] = useState<number>(20);

  const breakEvenTickets = calcBreakEven(finance.totalExpenses, ticketPrice);
  const balancePositive = finance.totalBalance >= 0;

  function handlePriceChange(e: React.ChangeEvent<HTMLInputElement>) {
    const val = parseFloat(e.target.value);
    if (!Number.isNaN(val) && val >= 0) {
      setTicketPrice(val);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Break-Even-Analyse</CardTitle>
      </CardHeader>
      <CardContent className="space-y-5">
        {/* Legende */}
        <ChartLegend />

        {/* Show-Bars */}
        {finance.breakEvenShows.length === 0 ? (
          <p className="text-sm text-text-muted">Keine Shows vorhanden.</p>
        ) : (
          <div className="space-y-2.5">
            {finance.breakEvenShows.map((detail) => (
              <ShowBar key={detail.showId} detail={detail} />
            ))}
          </div>
        )}

        {/* Gesamt-Saldo */}
        <div className="rounded-lg border border-border-subtle bg-bg-overlay px-4 py-3">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-wide text-text-muted">Gesamt-Saldo</p>
              <p className={cn('mt-0.5 text-xl font-bold', balancePositive ? 'text-success' : 'text-danger')}>
                {formatCurrency(finance.totalBalance)}
              </p>
            </div>
            <div className="text-right">
              <p className="text-xs text-text-muted">
                <span className="text-success">{finance.showsProfit} Gewinn</span>
                {' · '}
                <span className="text-danger">{finance.showsLoss} Verlust</span>
              </p>
              <p className="mt-0.5 text-xs text-text-muted">
                Einnahmen: {formatCurrency(finance.totalFee)}
              </p>
              <p className="text-xs text-text-muted">
                Ausgaben: {formatCurrency(finance.totalExpenses)}
              </p>
            </div>
          </div>
        </div>

        {/* Break-Even-Rechner */}
        <div className="rounded-lg border border-border-subtle bg-bg-overlay px-4 py-3 space-y-3">
          <p className="text-xs font-semibold uppercase tracking-wide text-text-muted">
            Break-Even-Rechner
          </p>
          <div className="flex items-end gap-3">
            <div className="flex-1 space-y-1">
              <Label htmlFor="ticket-price" className="text-xs text-text-secondary">
                Ticket-Preis (EUR)
              </Label>
              <Input
                id="ticket-price"
                type="number"
                min={0.01}
                step={0.5}
                value={ticketPrice}
                onChange={handlePriceChange}
                className="h-8 text-sm"
              />
            </div>
            <div className="flex-1">
              <p className="text-xs text-text-muted">Benötigte Tickets</p>
              <p className="mt-0.5 text-lg font-bold text-accent">
                {breakEvenTickets != null
                  ? breakEvenTickets.toLocaleString('de-DE')
                  : '–'}
              </p>
            </div>
          </div>
          {breakEvenTickets != null && (
            <p className="text-xs text-text-muted">
              Break-Even bei{' '}
              <strong className="text-text-primary">{breakEvenTickets.toLocaleString('de-DE')} Tickets</strong>
              {' '}à {formatCurrency(ticketPrice)} um{' '}
              {formatCurrency(finance.totalExpenses)} Ausgaben zu decken.
            </p>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
