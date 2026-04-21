# Datenmodell — Touring Client

Entity-Relationship-Diagramm und detaillierte Tabellen-Schemas für Supabase Postgres.

---

## Entity-Relationship-Übersicht

```
users (Supabase Auth)
  ↓ 1:N
tours
  ↓ 1:N
shows ←─────┐
  ↓ N:1     │
venues      │
  ↓ 1:N     │
documents   │
  ↓ 1:N     │
deal_extractions
  
external_events
  ↓ N:1
venues

proposed_changes (polymorphisch zu allen Entities)
alerts (1:N zu tours)
llm_calls (1:N zu users)
audit_log (polymorphisch)
jobs (async tasks)
```

---

## Core Entities

### users

**Beschreibung:** Authentifizierung via Supabase Auth. Wir erweitern nur mit Custom-Feldern.

**Tabelle:** `auth.users` (Supabase-managed) + Custom-Tabelle `public.user_profiles`

```sql
CREATE TABLE user_profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    org_id UUID,  -- V2: für Multi-Tenancy, V1: NULL
    role TEXT DEFAULT 'user',  -- 'admin', 'user', 'read_only'
    tier TEXT DEFAULT 'solo',  -- 'solo', 'agency', 'pro'
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_user_profiles_org ON user_profiles(org_id);
```

---

### tours

**Beschreibung:** Eine Tour (Sammlung von Shows über einen Zeitraum).

```sql
CREATE TABLE tours (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    org_id UUID,  -- V2: Multi-Tenancy
    
    -- Stammdaten
    name TEXT NOT NULL,
    artist TEXT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    
    -- Transportmittel
    transport_mode TEXT NOT NULL,  -- 'pkw', 'sprinter', 'nightliner'
    travel_party_size INT NOT NULL DEFAULT 1,
    has_double_driver BOOLEAN DEFAULT FALSE,
    
    -- Zielsetzung
    goal TEXT,  -- 'max_revenue', 'max_utilization', 'min_distance', 'promo_focus'
    
    -- Parameter-Gewichtung (JSONB für Flexibilität)
    constraint_weights JSONB DEFAULT '{
        "revenue": 1.0,
        "distance": 0.5,
        "weekend_focus": 0.8
    }'::jsonb,
    
    -- Geographische Constraints
    start_city TEXT,
    end_city TEXT,
    must_play_cities TEXT[],  -- Array von Städten
    
    -- Status
    status TEXT DEFAULT 'draft',  -- 'draft', 'planning', 'confirmed', 'ongoing', 'completed'
    
    -- Metadaten
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    CONSTRAINT valid_dates CHECK (end_date >= start_date),
    CONSTRAINT valid_transport CHECK (transport_mode IN ('pkw', 'sprinter', 'nightliner'))
);

CREATE INDEX idx_tours_user ON tours(user_id);
CREATE INDEX idx_tours_dates ON tours(start_date, end_date);
CREATE INDEX idx_tours_status ON tours(status);
```

---

### venues

**Beschreibung:** Spielstätten (Clubs, Hallen, Open-Air-Locations).

```sql
CREATE EXTENSION IF NOT EXISTS postgis;  -- Für Geo-Funktionen

CREATE TABLE venues (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,  -- Wer hat angelegt
    org_id UUID,
    
    -- Stammdaten
    name TEXT NOT NULL,
    address TEXT NOT NULL,
    city TEXT NOT NULL,
    country TEXT NOT NULL DEFAULT 'DE',  -- 'DE', 'AT', 'CH'
    postal_code TEXT,
    
    -- Geocoding
    lat NUMERIC(10, 7),  -- Latitude
    lng NUMERIC(10, 7),  -- Longitude
    geom GEOMETRY(Point, 4326),  -- PostGIS-Point für Spatial-Queries
    
    -- Kapazität
    capacity INT,
    capacity_type TEXT,  -- 'standing', 'seated', 'mixed'
    
    -- Deal-Informationen (können aus Deal-Extraction kommen)
    rent_amount NUMERIC(10, 2),
    rent_currency TEXT DEFAULT 'EUR',
    door_deal_artist_percentage NUMERIC(5, 2),  -- z. B. 70.00 für 70%
    door_deal_promoter_percentage NUMERIC(5, 2),
    gema_included BOOLEAN DEFAULT FALSE,
    
    -- Technische Infos
    curfew TIME,  -- z. B. 23:00
    load_in_time TIME,  -- z. B. 16:00
    stage_size TEXT,  -- z. B. "8m x 6m"
    has_backline BOOLEAN DEFAULT FALSE,
    
    -- Logistik
    parking_spots INT,
    parking_size TEXT,  -- 'small_van', 'sprinter', 'nightliner'
    
    -- Radius-Klausel
    radius_clause_km INT,  -- z. B. 150
    radius_clause_days_before INT,  -- z. B. 60
    radius_clause_days_after INT,  -- z. B. 30
    
    -- Kontakte (JSONB-Array)
    contacts JSONB DEFAULT '[]'::jsonb,
    /* Beispiel:
    [
        {
            "name": "Max Mustermann",
            "role": "Booker",
            "email": "max@venue.com",
            "phone": "+49 123 456789"
        }
    ]
    */
    
    -- Bewertung
    rating INT CHECK (rating >= 1 AND rating <= 10),
    notes TEXT,  -- Freitext-Notizen
    
    -- Metadaten
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_venues_user ON venues(user_id);
CREATE INDEX idx_venues_city ON venues(city);
CREATE INDEX idx_venues_geom ON venues USING GIST(geom);  -- Spatial-Index

-- Trigger: Geom automatisch aus lat/lng erzeugen
CREATE OR REPLACE FUNCTION update_venue_geom()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.lat IS NOT NULL AND NEW.lng IS NOT NULL THEN
        NEW.geom = ST_SetSRID(ST_MakePoint(NEW.lng, NEW.lat), 4326);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER venue_geom_trigger
BEFORE INSERT OR UPDATE ON venues
FOR EACH ROW EXECUTE FUNCTION update_venue_geom();
```

---

### shows

**Beschreibung:** Einzelne Show (Konzert) innerhalb einer Tour.

```sql
CREATE TABLE shows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tour_id UUID NOT NULL REFERENCES tours(id) ON DELETE CASCADE,
    venue_id UUID NOT NULL REFERENCES venues(id) ON DELETE RESTRICT,  -- Venue darf nicht gelöscht werden wenn Shows existieren
    
    -- Termin
    date DATE NOT NULL,
    doors_time TIME,
    show_start_time TIME,
    expected_end_time TIME,
    
    -- Status
    status TEXT DEFAULT 'tentative',  -- 'tentative', 'confirmed', 'cancelled'
    
    -- Deal-Snapshot (kopiert von Venue zum Zeitpunkt der Buchung)
    deal_snapshot JSONB,  -- Kopie aller Deal-Infos von Venue
    
    -- Finance
    expected_ticket_sales INT,
    ticket_price NUMERIC(10, 2),
    expected_revenue NUMERIC(10, 2),
    
    -- Off-Day-Marker
    is_off_day BOOLEAN DEFAULT FALSE,
    off_day_reason TEXT,  -- 'weekly_rest', 'travel', 'promotion'
    hotel_booked BOOLEAN DEFAULT FALSE,
    
    -- Metadaten
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    CONSTRAINT unique_venue_date UNIQUE(venue_id, date)
);

CREATE INDEX idx_shows_tour ON shows(tour_id);
CREATE INDEX idx_shows_venue ON shows(venue_id);
CREATE INDEX idx_shows_date ON shows(date);
```

---

### external_events

**Beschreibung:** Externe Shows/Events (Festivals, Gastauftritte) außerhalb der Haupt-Tour.

```sql
CREATE TABLE external_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    org_id UUID,
    
    -- Stammdaten
    name TEXT NOT NULL,  -- z. B. "Rock am Ring"
    type TEXT NOT NULL,  -- 'festival', 'guest_appearance', 'private_show'
    date DATE NOT NULL,
    venue_id UUID REFERENCES venues(id) ON DELETE SET NULL,  -- Optional: verknüpftes Venue
    
    -- Geo (falls kein Venue)
    lat NUMERIC(10, 7),
    lng NUMERIC(10, 7),
    city TEXT,
    country TEXT DEFAULT 'DE',
    
    -- Finance
    gae NUMERIC(10, 2),  -- Gage
    gae_currency TEXT DEFAULT 'EUR',
    
    -- Bewertung
    rating INT CHECK (rating >= 1 AND rating <= 10),
    notes TEXT,
    
    -- Status
    status TEXT DEFAULT 'pending',  -- 'pending', 'confirmed', 'cancelled'
    
    -- Metadaten
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_external_events_user ON external_events(user_id);
CREATE INDEX idx_external_events_date ON external_events(date);
```

---

## Dokumenten-Verwaltung

### documents

**Beschreibung:** Hochgeladene Dateien (PDFs, Excel, Word).

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    
    -- Datei-Info
    filename TEXT NOT NULL,
    storage_path TEXT NOT NULL,  -- Supabase-Storage-Path
    file_size_bytes BIGINT,
    mime_type TEXT,
    
    -- Typ
    document_type TEXT NOT NULL,  -- 'venue_contract', 'tech_rider', 'ticketing_report', 'other'
    
    -- Zuordnung (optional, polymorphisch)
    related_entity_type TEXT,  -- 'venue', 'tour', 'show'
    related_entity_id UUID,
    
    -- Text-Extraktion
    raw_text TEXT,  -- Extrahierter Text (via pypdf2/Tesseract)
    extraction_status TEXT DEFAULT 'pending',  -- 'pending', 'success', 'failed'
    
    -- Metadaten
    uploaded_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_documents_user ON documents(user_id);
CREATE INDEX idx_documents_related ON documents(related_entity_type, related_entity_id);
```

---

### deal_extractions

**Beschreibung:** LLM-extrahierte Daten aus Venue-Dokumenten.

```sql
CREATE TABLE deal_extractions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    venue_id UUID REFERENCES venues(id) ON DELETE SET NULL,
    
    -- Extrahierte Daten (JSONB für Flexibilität)
    extracted_data JSONB NOT NULL,
    /* Beispiel:
    {
        "rent": {"amount": 2500, "currency": "EUR", "confidence": 0.95},
        "door_deal": {"artist_percentage": 70, "promoter_percentage": 30, "confidence": 0.90},
        "curfew": "23:00",
        "contacts": [{"name": "...", "email": "..."}],
        "source_snippets": {"rent_source": "Miete: 2.500 € netto", ...}
    }
    */
    
    -- Confidence-Scores (JSONB-Map: field_name → confidence)
    confidence_scores JSONB,
    
    -- Status
    status TEXT DEFAULT 'pending_review',  -- 'pending_review', 'confirmed', 'rejected'
    reviewed_by UUID REFERENCES auth.users(id),
    reviewed_at TIMESTAMPTZ,
    
    -- LLM-Metadaten
    llm_model TEXT,  -- z. B. "google/gemini-2.5-pro"
    llm_cost_usd NUMERIC(10, 6),
    
    -- Metadaten
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_deal_extractions_document ON deal_extractions(document_id);
CREATE INDEX idx_deal_extractions_venue ON deal_extractions(venue_id);
CREATE INDEX idx_deal_extractions_status ON deal_extractions(status);
```

---

## LLM & Proposal-System

### proposed_changes

**Beschreibung:** Alle LLM-generierten Änderungen (Propose-then-Confirm).

```sql
CREATE TABLE proposed_changes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    
    -- Quelle
    source TEXT NOT NULL,  -- 'chat', 'alert', 'solver'
    
    -- Ziel-Entity (polymorphisch)
    entity_type TEXT NOT NULL,  -- 'show', 'tour', 'venue'
    entity_id UUID NOT NULL,
    
    -- Änderung (Diff-Format)
    diff JSONB NOT NULL,
    /* Beispiel:
    {
        "field": "date",
        "old_value": "2026-05-15",
        "new_value": "2026-05-16"
    }
    */
    
    -- Begründung
    rationale TEXT,
    confidence NUMERIC(3, 2),  -- 0.00 - 1.00
    
    -- Status
    status TEXT DEFAULT 'pending',  -- 'pending', 'accepted', 'rejected'
    user_comment TEXT,  -- Kommentar bei Reject
    resolved_at TIMESTAMPTZ,
    
    -- Metadaten
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_proposed_changes_user ON proposed_changes(user_id);
CREATE INDEX idx_proposed_changes_entity ON proposed_changes(entity_type, entity_id);
CREATE INDEX idx_proposed_changes_status ON proposed_changes(status);
```

---

### llm_calls

**Beschreibung:** Tracking aller LLM-API-Calls (Kosten, Performance).

```sql
CREATE TABLE llm_calls (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    
    -- Task-Info
    task_type TEXT NOT NULL,  -- 'deal_extraction', 'chat', 'tour_manipulation', ...
    
    -- LLM-Metadaten
    model TEXT NOT NULL,  -- z. B. "anthropic/claude-sonnet-4.5"
    prompt_tokens INT NOT NULL,
    completion_tokens INT NOT NULL,
    cost_usd NUMERIC(10, 6) NOT NULL,
    
    -- Performance
    elapsed_ms INT,
    
    -- Qualität
    confidence NUMERIC(3, 2),
    
    -- Metadaten
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_llm_calls_user ON llm_calls(user_id);
CREATE INDEX idx_llm_calls_user_month ON llm_calls(user_id, DATE_TRUNC('month', created_at));
CREATE INDEX idx_llm_calls_task ON llm_calls(task_type);
```

---

## Alerts & Jobs

### alerts

**Beschreibung:** Smart Alerts (Constraint-Violations, Warnings).

```sql
CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tour_id UUID NOT NULL REFERENCES tours(id) ON DELETE CASCADE,
    
    -- Alert-Info
    type TEXT NOT NULL,  -- 'driving_time_exceeded', 'radius_conflict', 'unrealistic_travel', 'missing_weekly_rest'
    severity TEXT NOT NULL,  -- 'info', 'warning', 'error'
    message TEXT NOT NULL,
    
    -- Kontext
    related_entity_type TEXT,  -- 'show', 'venue', 'leg'
    related_entity_id UUID,
    
    -- Lösungsvorschläge (JSONB-Array)
    proposed_solutions JSONB DEFAULT '[]'::jsonb,
    /* Beispiel:
    [
        {
            "description": "Verschiebe Show in München auf den nächsten Tag",
            "impact": "Reduziert Fahrzeit um 45 min"
        }
    ]
    */
    
    -- Status
    status TEXT DEFAULT 'open',  -- 'open', 'acknowledged', 'resolved', 'ignored'
    resolved_at TIMESTAMPTZ,
    
    -- Metadaten
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_alerts_tour ON alerts(tour_id);
CREATE INDEX idx_alerts_status ON alerts(status);
CREATE INDEX idx_alerts_severity ON alerts(severity);
```

---

### jobs

**Beschreibung:** Async-Jobs (Celery-Tasks).

```sql
CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    
    -- Job-Info
    type TEXT NOT NULL,  -- 'solve_route', 'extract_deal', 'parse_document', 'calculate_proximity'
    payload JSONB,  -- Input-Parameter
    
    -- Status
    status TEXT DEFAULT 'pending',  -- 'pending', 'running', 'success', 'failed'
    result JSONB,  -- Output-Daten
    error TEXT,  -- Error-Message bei Failure
    
    -- Timing
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    
    -- Metadaten
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_jobs_user ON jobs(user_id);
CREATE INDEX idx_jobs_status ON jobs(status);
```

---

## Audit & Logging

### audit_log

**Beschreibung:** Audit-Trail aller Änderungen.

```sql
CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    
    -- Aktion
    action TEXT NOT NULL,  -- 'create', 'update', 'delete'
    entity_type TEXT NOT NULL,
    entity_id UUID NOT NULL,
    
    -- Änderungen (JSONB-Diff)
    changes JSONB,
    /* Beispiel:
    {
        "date": {"old": "2026-05-15", "new": "2026-05-16"},
        "venue_id": {"old": "uuid-1", "new": "uuid-2"}
    }
    */
    
    -- Quelle
    source TEXT,  -- 'user', 'llm', 'solver'
    
    -- Metadaten
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_audit_log_user ON audit_log(user_id);
CREATE INDEX idx_audit_log_entity ON audit_log(entity_type, entity_id);
CREATE INDEX idx_audit_log_created ON audit_log(created_at DESC);
```

---

## Row-Level Security (RLS)

**Alle Tabellen bekommen RLS-Policies** (auch wenn V1 Single-User, für V2-ready).

**Beispiel (tours):**
```sql
ALTER TABLE tours ENABLE ROW LEVEL SECURITY;

-- User sieht nur eigene Touren
CREATE POLICY "Users can view own tours"
ON tours FOR SELECT
USING (auth.uid() = user_id);

-- User kann nur eigene Touren editieren
CREATE POLICY "Users can update own tours"
ON tours FOR UPDATE
USING (auth.uid() = user_id);

-- User kann eigene Touren erstellen
CREATE POLICY "Users can insert own tours"
ON tours FOR INSERT
WITH CHECK (auth.uid() = user_id);

-- User kann eigene Touren löschen
CREATE POLICY "Users can delete own tours"
ON tours FOR DELETE
USING (auth.uid() = user_id);
```

**Analog für alle anderen Tabellen** (venues, shows, documents, ...).

---

## Migrations-Strategie

**Tooling:** Supabase CLI (`supabase/migrations/`)

**Migrations-Dateien:**
```
supabase/migrations/
├── 20260421_001_initial_schema.sql        # Core-Tables
├── 20260421_002_rls_policies.sql          # RLS-Policies
├── 20260421_003_postgis_setup.sql         # PostGIS-Extension + Geo-Funktionen
├── 20260421_004_functions.sql             # Stored-Procedures (z. B. proximity-calc)
└── 20260421_005_seed.sql                  # Test-Daten (nur Dev)
```

**Apply:**
```bash
supabase db push
```

---

## Weiterführende Ressourcen

- **Supabase-Docs:** https://supabase.com/docs
- **PostGIS-Docs:** https://postgis.net/documentation/
- **pgvector (für Venue-Similarity V2):** https://github.com/pgvector/pgvector

---

**Letzte Aktualisierung:** 2026-04-21
