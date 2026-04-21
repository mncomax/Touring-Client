/** Marker für eine Show/Konzert auf der Karte */
export interface ShowMarker {
  id: string;
  lat: number;
  lon: number;
  city: string;
  date: string;
  /** 'confirmed' | 'option' | 'cancelled' */
  status: string;
  venueName?: string;
  isFixed: boolean;
}

/** Externer Event (Festival, Konkurrenz-Show) auf der Karte */
export interface ExternalEventMarker {
  id: string;
  lat: number;
  lon: number;
  title: string;
  type: string;
}

/** Fahrt-Segment zwischen zwei Shows (Solver-Output) */
export interface RouteSegment {
  from: ShowMarker;
  to: ShowMarker;
  durationHours: number;
  distanceKm: number;
}

/** Sperrzone um ein Venue (Radius-Klausel aus Vertrag) */
export interface RadiusClause {
  centerLat: number;
  centerLon: number;
  radiusKm: number;
  venueId: string;
  venueName: string;
  /** z. B. "90 Tage vor/nach Show" */
  daysRange: string;
}
