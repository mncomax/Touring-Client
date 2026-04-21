export type ExperienceLevel = 'basic' | 'normal' | 'expert';
export type TourObjective = 'max_shows' | 'min_distance' | 'max_revenue' | 'promo';
export type VehicleType = 'car' | 'sprinter' | 'nightliner';

export interface OnboardingData {
  complexity: ExperienceLevel;
  tourName: string;
  startDate: string;
  endDate: string;
  objective: TourObjective;
  vehicleType: VehicleType;
  driverCount: 1 | 2;
  crewSize: number;
  mandatoryCities: string[];
}

export const ONBOARDING_STEPS = [
  'Erfahrungslevel',
  'Tour-Grunddaten',
  'Transportmittel',
  'Pflicht-Städte',
  'Fertig',
] as const;

export type OnboardingStep = (typeof ONBOARDING_STEPS)[number];

export const STEPS_CAN_SKIP: boolean[] = [false, false, false, true, false];
