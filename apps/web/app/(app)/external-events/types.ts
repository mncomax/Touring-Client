export type ExternalEventType =
  | 'festival'
  | 'guest_appearance'
  | 'private_show'
  | 'other';

export type ExternalEventStatus = 'pending' | 'confirmed' | 'cancelled';

export interface ExternalEvent {
  id: string;
  user_id: string;
  name: string;
  type: ExternalEventType;
  date: string;
  venue_id?: string | null;
  lat?: number | null;
  lng?: number | null;
  city?: string | null;
  country: string;
  gae?: number | null;
  gae_currency: string;
  rating?: number | null;
  notes?: string | null;
  status: ExternalEventStatus;
  created_at: string;
  updated_at: string;
}

export interface ExternalEventCreate {
  name: string;
  type: ExternalEventType;
  date: string;
  lat?: number | null;
  lng?: number | null;
  city?: string | null;
  country?: string;
  gae?: number | null;
  gae_currency?: string;
  rating?: number | null;
  notes?: string | null;
  status?: ExternalEventStatus;
  url?: string | null;
}

export interface ExternalEventUpdate extends Partial<ExternalEventCreate> {}

export interface ExternalEventPage {
  items: ExternalEvent[];
  pagination: {
    total: number;
    page: number;
    page_size: number;
  };
}

export interface NearbyShow {
  show_id: string;
  venue_name: string;
  city: string;
  date: string;
  distance_km: number;
  /** Fahrzeit in Minuten — optional, kann fehlen wenn OSRM nicht verfügbar. */
  drive_minutes?: number | null;
}

export type RadiusConflictType = 'distance' | 'time' | 'both';

export interface RadiusConflict {
  venue_id: string;
  venue_name: string;
  clause_km: number;
  clause_days_before: number;
  clause_days_after: number;
  conflict_type: RadiusConflictType;
}

export interface ExternalEventWithProximity extends ExternalEvent {
  nearest_own_shows: NearbyShow[];
  radius_conflicts: RadiusConflict[];
  /** 0 = kein naher Show, 1 = ideal (nah + zeitlich passend) */
  proximity_score: number;
}

export interface ExternalEventsFilters {
  type?: ExternalEventType | '';
  status?: ExternalEventStatus | '';
  date_from?: string;
  date_to?: string;
}
