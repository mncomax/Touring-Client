'use client';

import { cn } from '@/lib/utils';
import type { ExperienceLevel, OnboardingData } from '../types';

interface StepExperienceProps {
  data: OnboardingData;
  onChange: (update: Partial<OnboardingData>) => void;
}

interface ExperienceOption {
  value: ExperienceLevel;
  title: string;
  subtitle: string;
  icon: string;
}

const OPTIONS: ExperienceOption[] = [
  {
    value: 'basic',
    title: 'Anfänger',
    subtitle: 'Ich plane meine erste Tour',
    icon: '🌱',
  },
  {
    value: 'normal',
    title: 'Erfahren',
    subtitle: 'Ich habe schon einige Touren gemacht',
    icon: '🎸',
  },
  {
    value: 'expert',
    title: 'Profi',
    subtitle: 'Feste Rahmenbedingungen, ich will direkt loslegen',
    icon: '⚡',
  },
];

export function StepExperience({ data, onChange }: StepExperienceProps) {
  return (
    <div>
      <h2 className="text-2xl font-bold text-text-primary mb-1">Wie viel Erfahrung hast du mit Tour-Planung?</h2>
      <p className="text-text-secondary mb-6">
        Wir passen die Einrichtung an dein Level an.
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {OPTIONS.map((opt) => {
          const isSelected = data.complexity === opt.value;
          return (
            <button
              key={opt.value}
              type="button"
              onClick={() => onChange({ complexity: opt.value })}
              className={cn(
                'flex flex-col gap-2 p-5 rounded-lg border text-left transition-all duration-150',
                'hover:border-accent/60 hover:bg-accent/5',
                isSelected
                  ? 'border-accent bg-accent/10 shadow-[0_0_0_1px] shadow-accent/30'
                  : 'border-border-subtle bg-bg-elevated',
              )}
            >
              <span className="text-2xl">{opt.icon}</span>
              <span className={cn('font-semibold text-base', isSelected ? 'text-accent' : 'text-text-primary')}>
                {opt.title}
              </span>
              <span className="text-sm text-text-secondary leading-snug">{opt.subtitle}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
