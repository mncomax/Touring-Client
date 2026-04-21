'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { apiFetch, ApiError } from '@/lib/api';
import { OnboardingProgress } from './onboarding-progress';
import { StepExperience } from './step-experience';
import { StepTourBasics } from './step-tour-basics';
import { StepVehicle } from './step-vehicle';
import { StepCities } from './step-cities';
import { StepDone } from './step-done';
import { STEPS_CAN_SKIP, type OnboardingData } from '../types';

const TOTAL_STEPS = 5;

const INITIAL_DATA: OnboardingData = {
  complexity: 'normal',
  tourName: '',
  startDate: '',
  endDate: '',
  objective: 'max_shows',
  vehicleType: 'sprinter',
  driverCount: 1,
  crewSize: 4,
  mandatoryCities: [],
};

interface TourCreateResponse {
  id: string;
}

function isStepValid(step: number, data: OnboardingData): boolean {
  switch (step) {
    case 0:
      return !!data.complexity;
    case 1:
      return data.tourName.trim().length > 0 && !!data.startDate && !!data.endDate;
    case 2:
      return !!data.vehicleType;
    case 3:
      return true; // optional
    case 4:
      return true;
    default:
      return true;
  }
}

export function OnboardingWizard() {
  const router = useRouter();
  const [currentStep, setCurrentStep] = useState(0);
  const [formData, setFormData] = useState<OnboardingData>(INITIAL_DATA);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function handleChange(update: Partial<OnboardingData>) {
    setFormData((prev) => ({ ...prev, ...update }));
    setError(null);
  }

  function goNext() {
    if (currentStep < TOTAL_STEPS - 1) {
      setCurrentStep((s) => s + 1);
    }
  }

  function goBack() {
    if (currentStep > 0) {
      setCurrentStep((s) => s - 1);
    }
  }

  async function handleSubmit() {
    setIsSubmitting(true);
    setError(null);

    try {
      // Tour anlegen
      const tour = await apiFetch<TourCreateResponse>('/tours', {
        method: 'POST',
        body: {
          name: formData.tourName,
          start_date: formData.startDate,
          end_date: formData.endDate,
          vehicle_type: formData.vehicleType,
          driver_count: formData.driverCount,
          crew_size: formData.crewSize,
        },
      });

      // Tour-Parameter setzen
      await apiFetch(`/tours/${tour.id}/parameters`, {
        method: 'PATCH',
        body: {
          objective: formData.objective,
          complexity: formData.complexity,
          mandatory_cities: formData.mandatoryCities,
        },
      });

      router.push('/dashboard');
    } catch (err) {
      if (err instanceof ApiError) {
        setError(`Fehler beim Erstellen der Tour (${err.status}). Bitte versuche es erneut.`);
      } else {
        setError('Ein unbekannter Fehler ist aufgetreten. Bitte versuche es erneut.');
      }
      setIsSubmitting(false);
    }
  }

  const canGoNext = isStepValid(currentStep, formData);
  const canSkipStep = STEPS_CAN_SKIP[currentStep];
  const isLastStep = currentStep === TOTAL_STEPS - 1;

  return (
    <div className="w-full max-w-2xl">
      {/* Header */}
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-text-primary tracking-tight">
          Touring <span className="text-accent">Client</span>
        </h1>
        <p className="text-text-muted text-sm mt-1">Tour-Planung einrichten</p>
      </div>

      {/* Progress */}
      <OnboardingProgress currentStep={currentStep} />

      {/* Schritt-Inhalt */}
      <div className="rounded-xl border border-border-subtle bg-bg-elevated p-6 sm:p-8 shadow-lg">
        {currentStep === 0 && <StepExperience data={formData} onChange={handleChange} />}
        {currentStep === 1 && <StepTourBasics data={formData} onChange={handleChange} />}
        {currentStep === 2 && <StepVehicle data={formData} onChange={handleChange} />}
        {currentStep === 3 && <StepCities data={formData} onChange={handleChange} />}
        {currentStep === 4 && <StepDone data={formData} isSubmitting={isSubmitting} />}

        {/* Fehler-Anzeige */}
        {error && (
          <div className="mt-4 rounded-md border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger">
            {error}
          </div>
        )}

        {/* Navigation */}
        <div className="flex items-center justify-between mt-8 pt-5 border-t border-border-subtle">
          <div>
            {currentStep > 0 && (
              <Button variant="ghost" size="md" onClick={goBack} disabled={isSubmitting}>
                ← Zurück
              </Button>
            )}
          </div>

          <div className="flex items-center gap-2">
            {canSkipStep && (
              <Button
                variant="secondary"
                size="md"
                onClick={goNext}
                disabled={isSubmitting}
              >
                Überspringen
              </Button>
            )}

            {isLastStep ? (
              <Button
                variant="default"
                size="md"
                onClick={handleSubmit}
                disabled={isSubmitting}
              >
                {isSubmitting ? 'Wird erstellt…' : 'Tour erstellen und starten'}
              </Button>
            ) : (
              <Button
                variant="default"
                size="md"
                onClick={goNext}
                disabled={!canGoNext}
              >
                Weiter →
              </Button>
            )}
          </div>
        </div>
      </div>

      {/* Schritt-Zähler mobile */}
      <p className="text-center text-xs text-text-muted mt-4">
        {currentStep + 1} / {TOTAL_STEPS} Schritten abgeschlossen
      </p>
    </div>
  );
}
