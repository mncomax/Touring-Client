'use client';

import { cn } from '@/lib/utils';
import type { OnboardingData, VehicleType } from '../types';

interface StepVehicleProps {
  data: OnboardingData;
  onChange: (update: Partial<OnboardingData>) => void;
}

interface VehicleOption {
  value: VehicleType;
  title: string;
  description: string;
  detail: string;
  icon: string;
}

const VEHICLES: VehicleOption[] = [
  {
    value: 'car',
    title: 'PKW',
    description: 'Kleines Setup, max. 5 Personen',
    detail: 'Ideal für Solo-Künstler oder Duo mit Backline-Versand',
    icon: '🚗',
  },
  {
    value: 'sprinter',
    title: 'Sprinter / Van',
    description: 'Band + Backline, bis 9 Personen',
    detail: 'Klassisches Band-Setup, alle Equipment im Fahrzeug',
    icon: '🚐',
  },
  {
    value: 'nightliner',
    title: 'Nightliner / Tour-Bus',
    description: 'Große Productions, Schlafmöglichkeit',
    detail: 'Fahrer-Pflichtruhe nach EU 561/2006 wird automatisch eingeplant',
    icon: '🚌',
  },
];

export function StepVehicle({ data, onChange }: StepVehicleProps) {
  return (
    <div>
      <h2 className="text-2xl font-bold text-text-primary mb-1">Transportmittel & Crew</h2>
      <p className="text-text-secondary mb-6">Wie reist du auf Tour?</p>

      <div className="space-y-6">
        {/* Fahrzeug-Auswahl */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {VEHICLES.map((v) => {
            const isSelected = data.vehicleType === v.value;
            return (
              <button
                key={v.value}
                type="button"
                onClick={() => onChange({ vehicleType: v.value })}
                className={cn(
                  'flex flex-col gap-2 p-5 rounded-lg border text-left transition-all duration-150',
                  'hover:border-accent/60 hover:bg-accent/5',
                  isSelected
                    ? 'border-accent bg-accent/10 shadow-[0_0_0_1px] shadow-accent/30'
                    : 'border-border-subtle bg-bg-elevated',
                )}
              >
                <span className="text-2xl">{v.icon}</span>
                <span className={cn('font-semibold text-base', isSelected ? 'text-accent' : 'text-text-primary')}>
                  {v.title}
                </span>
                <span className="text-sm text-text-secondary">{v.description}</span>
                <span className="text-xs text-text-muted leading-snug">{v.detail}</span>
              </button>
            );
          })}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
          {/* Anzahl Fahrer */}
          <div>
            <p className="text-sm font-medium text-text-secondary mb-2">Anzahl Fahrer</p>
            <div className="flex gap-2">
              {([1, 2] as const).map((n) => {
                const isSelected = data.driverCount === n;
                return (
                  <button
                    key={n}
                    type="button"
                    onClick={() => onChange({ driverCount: n })}
                    className={cn(
                      'flex-1 h-10 rounded-md border text-sm font-medium transition-all duration-150',
                      isSelected
                        ? 'border-accent bg-accent/10 text-accent'
                        : 'border-border-subtle bg-bg-elevated text-text-secondary hover:border-accent/50',
                    )}
                  >
                    {n === 1 ? '1 Fahrer' : '2 Fahrer (Double-Driver)'}
                  </button>
                );
              })}
            </div>
            {data.driverCount === 2 && (
              <p className="text-xs text-info mt-1.5">
                Double-Driver ermöglicht längere Etappen — der Solver plant Wechselpausen ein.
              </p>
            )}
          </div>

          {/* Crew-Größe */}
          <div>
            <label className="block text-sm font-medium text-text-secondary mb-2" htmlFor="crew-size">
              Crew-Größe (inkl. Fahrer)
              <span className="ml-2 text-accent font-bold">{data.crewSize}</span>
            </label>
            <input
              id="crew-size"
              type="range"
              min={1}
              max={15}
              value={data.crewSize}
              onChange={(e) => onChange({ crewSize: Number(e.target.value) })}
              className="w-full h-2 rounded-full appearance-none bg-bg-overlay accent-[#FFC233] cursor-pointer"
            />
            <div className="flex justify-between text-xs text-text-muted mt-1">
              <span>1</span>
              <span>15</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
