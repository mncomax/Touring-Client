import { formatCurrency } from '@/lib/format';
import { cn } from '@/lib/utils';
import type { ShowFinanceDetail } from '@/hooks/useTourFinance';

interface ShowFinanceRowProps {
  detail: ShowFinanceDetail;
  /** Optionale Ticket-Verkaufszahl aus dem Upload-Panel */
  ticketSales?: number | null;
}

/**
 * Kompakte Finance-Zeile für die Timeline-Ansicht einer Show.
 * Zeigt Fee | Ausgaben | Saldo und optionale Ticket-Verkaufszahl.
 * Color-coded Saldo: grün = Gewinn, rot = Verlust.
 */
export function ShowFinanceRow({ detail, ticketSales }: ShowFinanceRowProps) {
  const salesValue = ticketSales ?? detail.ticketSales;
  const balancePositive = detail.balance >= 0;

  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs tabular-nums">
      {/* Fee */}
      <span className="flex items-center gap-1 text-text-secondary">
        <span className="text-text-muted">Fee</span>
        <span className="font-medium text-success">{formatCurrency(detail.fee)}</span>
      </span>

      {/* Separator */}
      <span className="text-border-default" aria-hidden="true">·</span>

      {/* Ausgaben */}
      <span className="flex items-center gap-1 text-text-secondary">
        <span className="text-text-muted">Ausg.</span>
        <span className="font-medium text-danger">{formatCurrency(detail.expenses)}</span>
      </span>

      {/* Separator */}
      <span className="text-border-default" aria-hidden="true">·</span>

      {/* Saldo */}
      <span className="flex items-center gap-1">
        <span className="text-text-muted">Saldo</span>
        <span
          className={cn(
            'font-semibold',
            balancePositive ? 'text-success' : 'text-danger',
          )}
        >
          {balancePositive ? '+' : ''}
          {formatCurrency(detail.balance)}
        </span>
      </span>

      {/* Ticket-Verkauf (optional) */}
      {salesValue != null && (
        <>
          <span className="text-border-default" aria-hidden="true">·</span>
          <span className="flex items-center gap-1 text-text-secondary">
            <span className="text-text-muted">Tickets</span>
            <span className="font-medium text-info">
              {salesValue.toLocaleString('de-DE')}
            </span>
          </span>
        </>
      )}
    </div>
  );
}
