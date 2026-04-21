'use client';

import { AlertTriangle, CloudLightning, Wind, CheckCircle2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { useBatchWeather, type BatchWeatherRequest } from '@/hooks/useWeather';

interface ShowWithCoords {
  id: string;
  date: string;
  city?: string | null;
  venue_name?: string | null;
  lat: number;
  lon: number;
}

interface WeatherAlertWidgetProps {
  /** Shows der nächsten 14 Tage inkl. Koordinaten. */
  shows: ShowWithCoords[];
}

const RISK_CONFIG = {
  high: {
    label: 'Hohes Risiko',
    badgeVariant: 'danger' as const,
    icon: CloudLightning,
    rowClass: 'border-danger/20 bg-danger/5',
  },
  medium: {
    label: 'Mittleres Risiko',
    badgeVariant: 'warning' as const,
    icon: Wind,
    rowClass: 'border-warning/20 bg-warning/5',
  },
};

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString('de-DE', {
    weekday: 'short',
    day: '2-digit',
    month: 'short',
  });
}

export function WeatherAlertWidget({ shows }: WeatherAlertWidgetProps) {
  const batchRequests: BatchWeatherRequest[] = shows.map((s) => ({
    show_id: s.id,
    lat: s.lat,
    lon: s.lon,
    date: s.date,
  }));

  const { data, isLoading, isError } = useBatchWeather(batchRequests);

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <AlertTriangle className="h-4 w-4 text-warning" aria-hidden="true" />
            Wetter-Warnungen
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </CardContent>
      </Card>
    );
  }

  // Nur Shows mit Risiko anzeigen
  const alerts = (data ?? []).filter(
    (r) => r.weather && (r.weather.risk_level === 'high' || r.weather.risk_level === 'medium'),
  );

  // Show-Daten per ID nachschlagen
  const showsById = Object.fromEntries(shows.map((s) => [s.id, s]));

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <AlertTriangle
            className={alerts.length > 0 ? 'h-4 w-4 text-warning' : 'h-4 w-4 text-text-muted'}
            aria-hidden="true"
          />
          Wetter-Warnungen
          {alerts.length > 0 && (
            <Badge variant="warning" className="ml-auto">
              {alerts.length}
            </Badge>
          )}
        </CardTitle>
      </CardHeader>

      <CardContent>
        {isError && (
          <p className="text-sm text-text-muted">
            Wetterdaten konnten nicht geladen werden.
          </p>
        )}

        {!isError && alerts.length === 0 && (
          <div className="flex items-center gap-2 text-sm text-text-muted">
            <CheckCircle2 className="h-4 w-4 text-success shrink-0" aria-hidden="true" />
            <span>Keine Wetter-Warnungen für die nächsten 14 Tage.</span>
          </div>
        )}

        {alerts.length > 0 && (
          <ul className="space-y-2" aria-label="Wetter-Warnungen">
            {alerts.map((alert) => {
              const weather = alert.weather!;
              const show = showsById[alert.show_id];
              const config = RISK_CONFIG[weather.risk_level as 'high' | 'medium'];
              const Icon = config.icon;

              return (
                <li
                  key={alert.show_id}
                  className={`flex items-start gap-3 rounded-lg border p-3 ${config.rowClass}`}
                >
                  <Icon className="mt-0.5 h-4 w-4 shrink-0 text-current" aria-hidden="true" />
                  <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-medium text-text-primary truncate">
                        {show?.city ?? show?.venue_name ?? `Show ${alert.show_id.slice(0, 8)}`}
                      </span>
                      <span className="text-xs text-text-muted">
                        {show ? formatDate(show.date) : '–'}
                      </span>
                      <Badge variant={config.badgeVariant} className="ml-auto shrink-0 text-xs">
                        {config.label}
                      </Badge>
                    </div>
                    {weather.weather_description && (
                      <span className="text-xs text-text-secondary">
                        {weather.weather_description}
                        {weather.temp_max_c !== null && ` · ${weather.temp_max_c}°C`}
                        {weather.wind_speed_kmh !== null && ` · ${weather.wind_speed_kmh} km/h`}
                      </span>
                    )}
                    {weather.is_historical && (
                      <span className="text-xs text-text-muted italic">
                        Klimamittelwert (Ø 3 Jahre)
                      </span>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
