'use client';

import { cn } from '@/lib/utils';
import { ONBOARDING_STEPS } from '../types';

interface OnboardingProgressProps {
  currentStep: number;
}

export function OnboardingProgress({ currentStep }: OnboardingProgressProps) {
  return (
    <div className="w-full mb-8">
      <div className="flex items-center justify-between gap-2 mb-4">
        {ONBOARDING_STEPS.map((label, index) => {
          const isCompleted = index < currentStep;
          const isActive = index === currentStep;

          return (
            <div key={label} className="flex flex-col items-center flex-1 gap-1.5">
              <div className="flex items-center w-full">
                {index > 0 && (
                  <div
                    className={cn(
                      'h-px flex-1 transition-colors duration-300',
                      isCompleted ? 'bg-accent' : 'bg-border-subtle',
                    )}
                  />
                )}
                <div
                  className={cn(
                    'w-7 h-7 rounded-full flex items-center justify-center text-xs font-semibold shrink-0 transition-all duration-300',
                    isCompleted && 'bg-accent text-bg-base',
                    isActive && 'bg-accent/20 border-2 border-accent text-accent',
                    !isCompleted && !isActive && 'bg-bg-elevated border border-border-subtle text-text-muted',
                  )}
                >
                  {isCompleted ? (
                    <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
                      <path
                        d="M2 6L5 9L10 3"
                        stroke="currentColor"
                        strokeWidth="1.5"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>
                  ) : (
                    index + 1
                  )}
                </div>
                {index < ONBOARDING_STEPS.length - 1 && (
                  <div
                    className={cn(
                      'h-px flex-1 transition-colors duration-300',
                      isCompleted ? 'bg-accent' : 'bg-border-subtle',
                    )}
                  />
                )}
              </div>
              <span
                className={cn(
                  'text-xs text-center leading-tight hidden sm:block',
                  isActive ? 'text-accent font-medium' : isCompleted ? 'text-text-secondary' : 'text-text-muted',
                )}
              >
                {label}
              </span>
            </div>
          );
        })}
      </div>

      <p className="sm:hidden text-sm text-text-secondary text-center">
        Schritt {currentStep + 1} von {ONBOARDING_STEPS.length} —{' '}
        <span className="text-accent font-medium">{ONBOARDING_STEPS[currentStep]}</span>
      </p>
    </div>
  );
}
