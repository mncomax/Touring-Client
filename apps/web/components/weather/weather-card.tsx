'use client';

import { Sun, Cloud, CloudRain, CloudSnow, Zap, CloudDrizzle, Wind, Droplets, AlertTriangle, History, Radio } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import type { WeatherData } from '@/hooks/useWeather';

interface WeatherCardProps {
  weather: WeatherData;
  className?: string;
}

function WeatherIcon({ code, className }: { code: number | null; className?: string }) {
  const cls = cn('h-10 w-10 shrink-0', className);
  if (code === null) return <Cloud className={cn(cls, 'text-text-muted')} />;
  if (code === 0 || code === 1) return <Sun className={cn(cls, 'text-accent')} />;
  if (code <= 3) return <Cloud className={cn(cls, 'text-text-secondary')} />;
  if (code <= 48) return <Cloud className={cn(cls, 'text-text-muted')} />;
  if (code <= 67) return <CloudRain className={cn(cls, 'text-info')} />;
  if (code <= 77) return <CloudSnow className={cn(cls, 'text-info')} />;
  if (code <= 82) return <CloudDrizzle className={cn(cls, 'text-info')} />;
  if (code <= 86) return <CloudSnow className={cn(cls, 'text-info')} />;
  return <Zap className={cn(cls, 'text-danger')} />;
}

const RISK_MESSAGES: Record<string, string> = {
  high: 'Hohe Unwettergefahr — Alternativdatum prüfen',
  medium: 'Erhöhtes Wetterrisiko — Vorbereitung empfohlen',
};

export function WeatherCard({ weather, className }: WeatherCardProps) {
  const hasTemp = weather.temp_max_c !== null || weather.temp_min_c !== null;
  const riskMessage = RISK_MESSAGES[weather.risk_level];

  return (
    <Card className={cn('overflow-hidden', className)}>
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between gap-3">
          <CardTitle className="text-base">Wetter</CardTitle>
          {weather.is_historical ? (
            <Badge variant="default" className="gap-1 text-xs">
              <History className="h-3 w-3" aria-hidden="true" />
              Klimamittelwert (Ø 3 Jahre)
            </Badge>
          ) : (
            <Badge variant="success" className="gap-1 text-xs">
              <Radio className="h-3 w-3" aria-hidden="true" />
              Live-Vorhersage
            </Badge>
          )}
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Haupt-Anzeige: Icon + Beschreibung + Temperatur */}
        <div className="flex items-center gap-4">
          <WeatherIcon code={weather.weather_code} />
          <div className="flex flex-col gap-0.5">
            <span className="text-sm font-medium text-text-primary">
              {weather.weather_description ?? '–'}
            </span>
            {hasTemp && (
              <span className="text-2xl font-semibold tabular-nums text-text-primary">
                {weather.temp_min_c !== null && weather.temp_max_c !== null
                  ? `${weather.temp_min_c}° – ${weather.temp_max_c}°`
                  : `${weather.temp_max_c ?? weather.temp_min_c}°`}
                <span className="ml-1 text-sm font-normal text-text-muted">C</span>
              </span>
            )}
          </div>
        </div>

        {/* Details: Wind + Niederschlag */}
        <div className="flex flex-wrap gap-4">
          {weather.wind_speed_kmh !== null && (
            <div className="flex items-center gap-1.5 text-sm text-text-secondary">
              <Wind className="h-4 w-4 text-text-muted" aria-hidden="true" />
              <span>{weather.wind_speed_kmh} km/h</span>
            </div>
          )}
          {weather.precipitation_mm !== null && (
            <div className="flex items-center gap-1.5 text-sm text-text-secondary">
              <Droplets className="h-4 w-4 text-text-muted" aria-hidden="true" />
              <span>{weather.precipitation_mm} mm</span>
            </div>
          )}
        </div>

        {/* Risiko-Warnung */}
        {riskMessage && (
          <div
            className={cn(
              'flex items-start gap-2 rounded-md border p-3 text-sm',
              weather.risk_level === 'high'
                ? 'border-danger/30 bg-danger/10 text-danger'
                : 'border-warning/30 bg-warning/10 text-warning',
            )}
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{riskMessage}</span>
          </div>
        )}

        {/* Historischer Disclaimer */}
        {weather.is_historical && (
          <p className="text-xs text-text-muted">
            Keine Echtzeit-Prognose verfügbar. Anzeige basiert auf historischen
            Klimadaten (Ø letzte 3 Jahre, gleicher Zeitraum).
          </p>
        )}
      </CardContent>
    </Card>
  );
}
