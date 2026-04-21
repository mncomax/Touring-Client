'use client';

import { TrendingUp, TrendingDown, Scale } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { formatCurrency } from '@/lib/format';
import { useTourShows } from '@/hooks/useTour';
import { useTourFinance } from '@/hooks/useTourFinance';
import { cn } from '@/lib/utils';

interface FinanceKpiCardProps {
  title: string;
  value: number;
  icon: React.ReactNode;
  colorClass: string;
  subtitle?: string;
}

function FinanceKpiCard({ title, value, icon, colorClass, subtitle }: FinanceKpiCardProps) {
  return (
    <Card>
      <CardHeader className="pb-1">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-medium text-text-secondary">{title}</CardTitle>
          <span className={cn('rounded-md p-1.5', colorClass)}>{icon}</span>
        </div>
      </CardHeader>
      <CardContent className="pt-1">
        <p className={cn('text-2xl font-bold', colorClass)}>{formatCurrency(value)}</p>
        {subtitle && (
          <p className="mt-1 text-xs text-text-muted">{subtitle}</p>
        )}
      </CardContent>
    </Card>
  );
}

interface FinanceOverviewProps {
  /** Tour-ID für den API-Fetch der Shows. */
  tourId: string;
}

/**
 * Haupt-Finance-Widget auf dem Dashboard.
 * Zeigt 3 KPI-Cards: Einnahmen, Ausgaben, Ergebnis.
 * Berechnet alle Werte client-seitig aus den Show-Daten ohne separaten Finance-Endpoint.
 */
export function FinanceOverview({ tourId }: FinanceOverviewProps) {
  const { data: showPage, isLoading, isError } = useTourShows(tourId);
  const shows = showPage?.items ?? [];
  const finance = useTourFinance(shows);

  if (isLoading) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[0, 1, 2].map((i) => (
          <Card key={i}>
            <CardHeader>
              <Skeleton className="h-4 w-28" />
            </CardHeader>
            <CardContent>
              <Skeleton className="h-8 w-36" />
              <Skeleton className="mt-1 h-3 w-24" />
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  if (isError) {
    return (
      <div className="rounded-xl border border-border-subtle bg-bg-elevated px-6 py-4 text-sm text-text-muted">
        Finance-Daten konnten nicht geladen werden.
      </div>
    );
  }

  const balancePositive = finance.totalBalance >= 0;

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
      <FinanceKpiCard
        title="Einnahmen gesamt"
        value={finance.totalFee}
        icon={<TrendingUp className="h-4 w-4" aria-hidden="true" />}
        colorClass="text-success"
        subtitle={`${finance.showsProfit + finance.showsLoss} Shows berücksichtigt`}
      />

      <FinanceKpiCard
        title="Ausgaben gesamt"
        value={finance.totalExpenses}
        icon={<TrendingDown className="h-4 w-4" aria-hidden="true" />}
        colorClass="text-danger"
        subtitle={`${finance.showsLoss} Show${finance.showsLoss === 1 ? '' : 's'} mit Verlust`}
      />

      <FinanceKpiCard
        title="Ergebnis"
        value={finance.totalBalance}
        icon={<Scale className="h-4 w-4" aria-hidden="true" />}
        colorClass={balancePositive ? 'text-success' : 'text-danger'}
        subtitle={balancePositive ? 'Tour im Plus' : 'Tour im Minus'}
      />
    </div>
  );
}
