'use client';

import { useState, type KeyboardEvent } from 'react';
import { cn } from '@/lib/utils';
import type { OnboardingData } from '../types';

interface StepCitiesProps {
  data: OnboardingData;
  onChange: (update: Partial<OnboardingData>) => void;
}

export function StepCities({ data, onChange }: StepCitiesProps) {
  const [inputValue, setInputValue] = useState('');

  function addCity(city: string) {
    const trimmed = city.trim();
    if (!trimmed || data.mandatoryCities.includes(trimmed)) return;
    onChange({ mandatoryCities: [...data.mandatoryCities, trimmed] });
    setInputValue('');
  }

  function removeCity(city: string) {
    onChange({ mandatoryCities: data.mandatoryCities.filter((c) => c !== city) });
  }

  function handleKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      addCity(inputValue);
    }
    if (e.key === 'Backspace' && inputValue === '' && data.mandatoryCities.length > 0) {
      removeCity(data.mandatoryCities[data.mandatoryCities.length - 1]);
    }
  }

  return (
    <div>
      <h2 className="text-2xl font-bold text-text-primary mb-1">Pflicht-Städte</h2>
      <p className="text-text-secondary mb-2">
        Gibt es Städte, die auf jeden Fall auf der Tour sein müssen?
      </p>
      <p className="text-xs text-text-muted mb-6">
        Diese Städte werden als Pflicht-Stops eingeplant — der Solver berücksichtigt sie als harte Constraints.
      </p>

      {/* Tag-Input */}
      <div
        className={cn(
          'min-h-[48px] w-full rounded-md border border-border-default bg-bg-elevated px-3 py-2',
          'flex flex-wrap gap-2 items-center',
          'focus-within:ring-2 focus-within:ring-accent focus-within:ring-offset-2 focus-within:ring-offset-bg-base',
        )}
      >
        {data.mandatoryCities.map((city) => (
          <span
            key={city}
            className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-accent/15 border border-accent/30 text-accent text-sm font-medium"
          >
            {city}
            <button
              type="button"
              onClick={() => removeCity(city)}
              aria-label={`${city} entfernen`}
              className="text-accent/70 hover:text-accent transition-colors ml-0.5"
            >
              <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
                <path d="M2 2L10 10M10 2L2 10" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
              </svg>
            </button>
          </span>
        ))}
        <input
          type="text"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={handleKeyDown}
          onBlur={() => addCity(inputValue)}
          placeholder={data.mandatoryCities.length === 0 ? 'Stadt eingeben + Enter' : 'Weitere Stadt…'}
          className="flex-1 min-w-[140px] bg-transparent text-sm text-text-primary placeholder:text-text-muted outline-none"
        />
      </div>

      <p className="text-xs text-text-muted mt-2">
        Drücke <kbd className="px-1 py-0.5 rounded bg-bg-overlay border border-border-subtle text-text-secondary text-xs">Enter</kbd> oder{' '}
        <kbd className="px-1 py-0.5 rounded bg-bg-overlay border border-border-subtle text-text-secondary text-xs">,</kbd> um eine Stadt hinzuzufügen.
      </p>

      {data.mandatoryCities.length > 0 && (
        <p className="text-sm text-text-secondary mt-4">
          <span className="text-accent font-semibold">{data.mandatoryCities.length}</span>{' '}
          {data.mandatoryCities.length === 1 ? 'Pflicht-Stadt' : 'Pflicht-Städte'} eingetragen.
        </p>
      )}
    </div>
  );
}
