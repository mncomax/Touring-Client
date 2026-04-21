import { Sun, Cloud, CloudRain, CloudSnow, Zap, CloudDrizzle, AlertTriangle } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Tooltip } from '@/components/ui/tooltip';
import type { WeatherData } from '@/hooks/useWeather';

interface WeatherBadgeProps {
  weather: WeatherData;
  className?: string;
}

function WeatherIcon({ code, className }: { code: number | null; className?: string }) {
  const cls = cn('h-4 w-4 shrink-0', className);
  if (code === null) return <Cloud className={cls} />;
  if (code === 0 || code === 1) return <Sun className={cn(cls, 'text-accent')} />;
  if (code <= 3) return <Cloud className={cn(cls, 'text-text-secondary')} />;
  if (code <= 48) return <Cloud className={cn(cls, 'text-text-muted')} />;
  if (code <= 67) return <CloudRain className={cn(cls, 'text-info')} />;
  if (code <= 77) return <CloudSnow className={cn(cls, 'text-info')} />;
  if (code <= 82) return <CloudDrizzle className={cn(cls, 'text-info')} />;
  if (code <= 86) return <CloudSnow className={cn(cls, 'text-info')} />;
  // 95–99: Gewitter
  return <Zap className={cn(cls, 'text-danger')} />;
}

export function WeatherBadge({ weather, className }: WeatherBadgeProps) {
  const tempLabel =
    weather.temp_min_c !== null && weather.temp_max_c !== null
      ? `${weather.temp_min_c}–${weather.temp_max_c}°`
      : weather.temp_max_c !== null
        ? `${weather.temp_max_c}°`
        : null;

  const badge = (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs',
        weather.is_historical ? 'text-text-muted' : 'text-text-secondary',
        className,
      )}
    >
      <WeatherIcon code={weather.weather_code} />
      {tempLabel && <span>{tempLabel}</span>}
      {weather.risk_level === 'high' && (
        <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-danger" aria-label="Hohes Wetterrisiko" />
      )}
    </span>
  );

  if (weather.is_historical) {
    return (
      <Tooltip content="Historischer Durchschnitt (Ø 3 Jahre)" side="top">
        {badge}
      </Tooltip>
    );
  }

  return badge;
}
