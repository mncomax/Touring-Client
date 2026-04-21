# Architektur — Touring Client

Dieses Dokument beschreibt die System-Architektur auf technischer Ebene nach dem C4-Modell (vereinfacht). Für Domain-Begriffe siehe [`docs/DOMAIN_GLOSSARY.md`](docs/DOMAIN_GLOSSARY.md).

---

## System-Context (C4 Level 1)

```
┌─────────────────────────────────────────────────────────────────┐
│                         Touring Client                           │
│  (KI-gestützte Tour-Planungs-Software für Artist Management)    │
└────────────┬────────────────────────────────────────────┬────────┘
             │                                            │
    ┌────────▼────────┐                          ┌────────▼────────┐
    │  Booking Agent  │                          │ Artist Manager  │
    │  (Primary User) │                          │  (Primary User) │
    └─────────────────┘                          └─────────────────┘

Externe Systeme (API-Integration):
  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
  │  OpenRouter  │  │ Stadia Maps  │  │  Supabase    │  │ Open-Meteo   │
  │  (LLM-API)   │  │ (OSRM Cloud) │  │ (DB + Auth)  │  │  (Weather)   │
  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘
```

---

## Container-Diagramm (C4 Level 2)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Browser (User)                                  │
└────────────────────────────────┬────────────────────────────────────────────┘
                                 │ HTTPS
                    ┌────────────▼──────────────┐
                    │   Next.js 15 Frontend     │
                    │   - App Router (RSC)      │
                    │   - shadcn/ui Components  │
                    │   - MapLibre GL           │
                    │   - Supabase Auth Client  │
                    └───┬────────────────────┬──┘
                        │ REST               │ WebSocket (Realtime)
            ┌───────────▼──────┐        ┌───▼───────────────┐
            │  FastAPI Backend │        │  Supabase Cloud   │
            │  - REST-Routen   │◄───────┤  - Postgres       │
            │  - LLM-Gateway   │ Auth   │  - PostGIS        │
            │  - Solver-Jobs   │ JWT    │  - pgvector       │
            │  - OSRM-Client   │        │  - Storage        │
            └──┬─────┬─────┬───┘        └───────────────────┘
               │     │     │
      ┌────────▼──┐  │  ┌──▼────────────┐
      │  Redis    │  │  │ OSRM (Docker) │
      │  (Queue)  │  │  │ - DACH-Graph  │
      └─────┬─────┘  │  │ - Matrix-API  │
            │        │  └───────────────┘
      ┌─────▼─────┐  │
      │  Celery   │  │
      │  Workers  │  │
      └───────────┘  │
                     │
          ┌──────────▼─────────────┐
          │  OpenRouter API        │
          │  - Claude Sonnet 4.5   │
          │  - Claude Haiku 4.5    │
          │  - Gemini 2.5 Pro      │
          └────────────────────────┘
```

---

## Komponenten-Übersicht

### Frontend (`apps/web/`)

**Technologie:** Next.js 15 (App Router), TypeScript, Tailwind CSS, shadcn/ui, MapLibre GL JS

**Hauptkomponenten:**

- **Auth-Layer** (`app/(auth)/`): Login/Logout, Session-Management via Supabase Auth
- **Dashboard** (`app/(dashboard)/`): Haupt-UI mit Sidebar, Topbar, Content-Area
- **Tour-Planner** (`app/(dashboard)/tours/[id]/plan/`): Interaktive Karte + Parameter-Panel + Timeline
- **Venue-Management** (`app/(dashboard)/venues/`): Tabelle, Detail-Sheet, Upload-Widget
- **External-Events** (`app/(dashboard)/external-events/`): Liste, Proximity-Visualisierung
- **Chat-Panel** (`components/chat/`): Floating Panel, LLM-Dialog, Propose-then-Confirm-UI
- **Map-Component** (`components/map/`): MapLibre-Wrapper, Route-Rendering, Radius-Overlays
- **Finance-Widgets** (`components/widgets/finance/`): Break-Even-Cards, Budget-Tracker
- **Weather-Widget** (`components/widgets/weather/`): Historische/Live-Daten

**State-Management:**
- Server Components wo möglich (Daten-Fetching auf Server)
- Client Components für Interaktivität (Zustand, Formulare)
- Supabase Realtime für Live-Updates (Job-Status, Alerts)

**API-Client:**
- Generiert aus OpenAPI-Spec via `openapi-typescript`
- Type-safe Fetching, automatische Error-Handling

---

### Backend (`apps/api/`)

**Technologie:** Python 3.12, FastAPI, uv (Package-Manager), Pydantic V2

**Schichten (Hexagonal Architecture):**

```
Routes (HTTP-Layer)
   ↓
Services (Business Logic)
   ↓
Repositories (Data Access)
   ↓
Supabase / Redis
```

**Module:**

#### 1. Routes (`app/routes/`)

REST-Endpoints nach Ressource:
- `/tours` — Tour-CRUD, Parametergewichtung, Solver-Trigger
- `/venues` — Venue-CRUD, PDF-Upload, Deal-Extraction-Review
- `/shows` — Show-CRUD, Show-zu-Tour-Zuordnung
- `/external-events` — External-Event-CRUD, Proximity-Berechnung
- `/documents` — File-Upload (Supabase Storage), PDF-Parsing-Trigger
- `/jobs` — Async-Job-Status-Polling
- `/chat` — Natural-Language-Dialog, Tool-Calling
- `/proposals` — ProposedChange-CRUD, Confirm/Reject-Endpoints
- `/alerts` — Smart-Alerts, Lösungsvorschläge

Alle Routen geschützt via `Depends(verify_supabase_jwt)`.

#### 2. Services (`app/services/`)

Business-Logic-Layer, **keine** direkten DB-Aufrufe:

- **TourService** — Tour-Lifecycle, Constraint-Validation
- **VenueService** — Venue-Geocoding (Nominatim), Radius-Berechnung
- **ShowService** — Show-Scheduling, Konflikt-Detection
- **ExternalEventService** — Proximity-Berechnung, Radius-Overlap
- **DocumentService** — PDF-Text-Extraction (pypdf2 + Tesseract-Fallback)
- **DealExtractionService** — LLM-basierte Daten-Extraktion mit Confidence-Score
- **ProposalService** — ProposedChange-Lifecycle, Audit-Log-Eintrag
- **AlertService** — Constraint-Violation-Detection, LLM-basierte Alternative-Generation
- **ChatService** — LLM-Dialog, Tool-Calling zu internen Services
- **FinanceService** — Break-Even-Berechnung, Ticket-Sales-Import
- **WeatherService** — Open-Meteo-Client, historische/Forecast-Daten, Caching

#### 3. LLM-Gateway (`app/llm/`)

Zentrale Abstraktionsschicht für alle LLM-Calls:

**Kern-Komponenten:**
- `openrouter_client.py` — HTTP-Client, Retry-Logic, Rate-Limiting
- `task_router.py` — Task-Typ → Modell-Mapping (Tier 1–4)
- `structured_output.py` — JSON-Schema-Validation, Pydantic-Integration
- `cost_tracker.py` — Speichert alle Calls in `llm_calls` Tabelle (Tokens, Cost)
- `confidence.py` — Confidence-Score-Berechnung pro Task

**Task-zu-Modell-Mapping:**

```python
TASK_MODEL_MAP = {
    "deal_extraction": "google/gemini-2.5-pro",  # Long-Context
    "finance_validation": "anthropic/claude-sonnet-4.5",  # Höchste Genauigkeit
    "chat": "anthropic/claude-haiku-4.5",  # Schnell, günstig
    "tour_manipulation": "anthropic/claude-haiku-4.5",
    "alert_alternatives": "anthropic/claude-sonnet-4.5",
    "geocoding_plausibility": "google/gemini-2.5-flash",  # Bulk
}
```

**Fallback-Chain:**
1. Primary Model (aus Map)
2. Wenn Confidence < Threshold → Upgrade auf nächst-höheres Tier
3. Wenn Rate-Limit → Fallback auf alternatives Modell

**Anti-Halluzinations-Maßnahmen:**
- Structured Output (JSON Schema) mit `strict: true`
- Source-Snippet aus Original-Dokument mitloggen
- Confidence-Score pro extrahiertem Feld
- Human-in-the-Loop obligatorisch bei Tier-1-Tasks

Siehe [`docs/LLM_STRATEGY.md`](docs/LLM_STRATEGY.md) für Details.

#### 4. Routing-Layer (`app/routing/`)

**OSRM-Client:**
- `osrm_client.py` — Wrapper für OSRM Table-API (Matrix) und Route-API
- Primär: lokaler OSRM-Docker-Container
- Fallback: Stadia Maps OSRM Cloud (via `STADIA_MAPS_KEY`)

**Funktionen:**
- `calculate_matrix(coords)` → n×n Distanz-/Zeitmatrix (Input für Solver)
- `get_route(start, end, waypoints)` → GeoJSON-Route für Karten-Rendering
- `geocode(address)` → lat/lng via Nominatim (OpenStreetMap-Geocoder)

**Performance:**
- Matrix-Request (20×20 Venues): ~50–200 ms (OSRM lokal), ~100–500 ms (Cloud)
- Route-Request (1000 km): ~10–50 ms

Siehe [`docs/ROUTING_STRATEGY.md`](docs/ROUTING_STRATEGY.md).

#### 5. Solver-Modul (`packages/solver/`)

**Technologie:** Google OR-Tools (CP-SAT + VRP), Python Package

**Schichten:**

```
SolverAdapter (Interface)
   ↓
VRPTWSolver (OR-Tools Implementation)
   ↓
ConstraintBuilder (EU-561/2006-Logik)
   ↓
CP-SAT Solver
```

**Harte Constraints (unverhandelbar):**

1. **Lenk-/Ruhezeiten (EU 561/2006):**
   - Max. 9h Lenkzeit/Tag (variable: 2×/Woche 10h)
   - Max. 56h/Woche, max. 90h/2 Wochen
   - 45-min-Pause nach 4,5h Fahrzeit (oder 2× 15 min + 30 min)
   - 11h tägliche Ruhe (reduzierbar auf 9h, max. 3×/Woche)
   - 45h wöchentliche Ruhe **NICHT im Fahrzeug** → Hotel-Off-Day obligatorisch nach 6 Tagen

2. **Radius-Klauseln:**
   - Pre-Filter auf Venue-Pool (4D: lat, lng, t_from, t_to)
   - Bei Konflikt: Venue wird aus Kandidaten-Set entfernt

3. **Venue-Kapazität:**
   - Transportmittel muss vor Tür passen (Nightliner → 12m Länge, Parkplatz-Check)
   - Bühne groß genug für Produktion

4. **Grenzwartezeiten:**
   - Schweiz: +30–60 min für Carnet-ATA-Zollabfertigung (wenn Equipment >500 kg)
   - UK (falls später): +60–120 min

**Soft Constraints (gewichtet via Parameter-Tier-System):**

- Maximaler Umsatz (Venue-Kapazität × Ticket-Preis × erwartete Auslastung)
- Minimale Fahrstrecke (Gesamtkilometer)
- Wochenend-Fokus (Freitag/Samstag höher gewichtet)
- Wunschstädte des Artists (aus Onboarding-Prozess)
- Off-Day-Präferenzen (bestimmte Städte für freie Tage)

**Input:**
```python
ProblemDefinition(
    tour_id: UUID,
    venues: List[Venue],  # Kandidaten nach Radius-Filter
    start_city: str,
    end_city: str,
    date_range: (date, date),
    must_play_cities: List[str],
    transport: TransportMode,  # PKW | SPRINTER | NIGHTLINER
    travel_party_size: int,
    constraint_weights: Dict[str, float],  # Tier-System
)
```

**Output:**
```python
Solution(
    route: List[Show],  # Reihenfolge + Datum pro Show
    total_distance_km: float,
    total_driving_hours: float,
    off_days: List[OffDay],  # Hotel-Location + Begründung
    violations: List[ConstraintViolation],  # Falls Lösung nicht perfekt
    cost_breakdown: Dict[str, float],  # Umsatz, Kosten, Profit
    solve_time_ms: int,
)
```

**Performance-Ziel:**
- 10–15 Venues: <2 s
- 20–30 Venues: <10 s
- 30+ Venues: <30 s (Time-Limit, danach Best-Effort)

**Austauschbarkeit:**
Via `SolverAdapter`-Interface kann OR-Tools später durch Timefold/OptaPlanner ersetzt werden (z. B. für komplexere Multi-Depot-Szenarien).

Siehe [`docs/EU_DRIVING_RULES.md`](docs/EU_DRIVING_RULES.md) für rechtliche Details.

#### 6. Job-Queue (`app/workers/`)

**Technologie:** Redis + Celery

**Async-Tasks:**
- `solve_tour_route(tour_id)` — VRP-Solver-Run (10–30 s)
- `extract_deal_from_pdf(document_id)` — LLM-Extraktion (5–15 s)
- `parse_document(document_id)` — PDF-Text-Extraction (1–3 s)
- `calculate_proximity(external_event_id, tour_id)` — Geo-Proximity-Berechnung (1–2 s)
- `generate_alert_alternatives(alert_id)` — LLM-basierte Lösungsvorschläge (3–8 s)

**Status-Tracking:**
- Job-Status in Redis gespeichert (pending/running/success/failed)
- Frontend pollt `/jobs/{job_id}` oder nutzt Supabase Realtime

**Error-Handling:**
- Retry mit exponential backoff (max. 3 Versuche)
- Bei final failure: Alert an User, Job-Details in `job_failures` Tabelle

#### 7. Repositories (`app/repositories/`)

Data-Access-Layer, kapselt Supabase-Zugriffe:

- **TourRepository** — CRUD + Custom-Queries (z. B. "alle Touren im Zeitraum X")
- **VenueRepository** — CRUD + Geo-Queries (PostGIS: ST_Distance)
- **ShowRepository** — CRUD + Join-Queries (Show + Venue + Tour)
- **ExternalEventRepository** — CRUD + Proximity-Queries
- **DocumentRepository** — CRUD + Supabase-Storage-Referenzen
- **ProposalRepository** — CRUD + Audit-Log-Verknüpfung

**Pattern:**
```python
class VenueRepository:
    def __init__(self, supabase: Client):
        self.supabase = supabase

    def find_by_id(self, venue_id: UUID) -> Venue | None:
        response = self.supabase.table("venues").select("*").eq("id", venue_id).execute()
        return Venue(**response.data[0]) if response.data else None

    def find_within_radius(self, lat: float, lng: float, radius_km: float) -> List[Venue]:
        # PostGIS-Query via RPC
        response = self.supabase.rpc("venues_within_radius", {
            "lat": lat, "lng": lng, "radius": radius_km
        }).execute()
        return [Venue(**v) for v in response.data]
```

---

## Datenmodell (vereinfacht)

```sql
-- Haupt-Entities
tours (id, name, artist, date_range, transport_mode, travel_party_size, ...)
venues (id, name, address, lat, lng, capacity, deal_snapshot, rating, ...)
shows (id, tour_id FK, venue_id FK, date, status, deal_snapshot_at_booking, ...)
external_events (id, name, date, venue_id FK, gae, rating, status, ...)

-- Dokumenten-Verwaltung
documents (id, type, filename, storage_path, uploaded_by, uploaded_at, raw_text, ...)
deal_extractions (id, document_id FK, venue_id FK, extracted_data JSONB, confidence_scores JSONB, status, ...)

-- LLM & Auditing
proposed_changes (id, source, entity_type, entity_id, diff JSONB, rationale, confidence, status, ...)
llm_calls (id, task_type, model, prompt_tokens, completion_tokens, cost, confidence, created_at, ...)
audit_log (id, user_id, action, entity_type, entity_id, changes JSONB, timestamp, ...)

-- Jobs & Alerts
jobs (id, type, payload JSONB, status, result JSONB, started_at, completed_at, ...)
alerts (id, tour_id FK, type, severity, message, proposed_solutions JSONB, created_at, ...)

-- Geo-Erweiterungen (PostGIS)
-- venues.geom: POINT(lng, lat)
-- radius_clauses.geom: POLYGON (wenn komplexe Sperrzonen)
```

**Beziehungen:**
- Tour 1:N Shows
- Venue 1:N Shows
- Venue 1:N ExternalEvents (optional)
- Tour 1:N Alerts
- Document 1:N DealExtractions
- Show/Tour/Venue 1:N ProposedChanges (polymorphisch)

Vollständiges Schema: [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md)

---

## Datenfluss-Beispiele

### 1. Venue-PDF-Upload → Deal-Extraktion

```
User Upload PDF
   ↓
POST /documents (Frontend)
   ↓
DocumentService.upload() → Supabase Storage
   ↓
Trigger: parse_document Celery-Task
   ↓
pypdf2 extrahiert Text (oder Tesseract bei Scan)
   ↓
Trigger: extract_deal_from_pdf Celery-Task
   ↓
LLM-Gateway: Gemini 2.5 Pro (Long-Context)
   ↓ JSON-Schema-Output
DealExtractionService speichert in deal_extractions (status=pending_review)
   ↓
WebSocket-Push: "Extraction ready for review"
   ↓
Frontend zeigt Diff-View mit Confidence-Badges
   ↓
User bestätigt → POST /deal-extractions/{id}/confirm
   ↓
Daten werden in venues-Tabelle geschrieben + Audit-Log
```

### 2. Tour-Route-Optimierung

```
User klickt "Route optimieren"
   ↓
POST /tours/{id}/solve (Frontend)
   ↓
TourService.trigger_solve()
   ↓
Celery-Task: solve_tour_route(tour_id)
   ↓
1. Laden: Tour + Venues + Shows
2. Radius-Filter: Venues mit Konflikten ausschließen
3. OSRM-Matrix: Distanz/Zeit zwischen allen Venues
4. OR-Tools-Solver:
   - Harte Constraints (Lenkzeit, Pausen, Hotels)
   - Soft Constraints (Umsatz, Distanz, Wochenend-Fokus)
   - Time-Limit: 30 s
5. Rückgabe: Solution mit Route + Violations
   ↓
ProposalService.create_from_solver(solution)
   ↓
Frontend-Polling: GET /jobs/{job_id} → status=completed
   ↓
Frontend zeigt ProposedChange-Karte:
   - Alte Route vs. Neue Route
   - Cost-Breakdown
   - Violations (falls vorhanden)
   - Accept/Reject-Buttons
   ↓
User akzeptiert → PUT /proposals/{id}/accept
   ↓
Shows werden aktualisiert, Route auf Karte neu gerendert
```

### 3. Chat → Tour-Manipulation

```
User: "Verschiebe München auf Freitag"
   ↓
POST /chat/message
   ↓
ChatService.process()
   ↓
LLM-Gateway: Claude Haiku 4.5 mit Tool-Calling
   ↓ Funktion: move_show(city="München", target_date="Freitag")
TourService.create_move_proposal()
   ↓
Prüfe:
  - Ist Freitag in Tour-Zeitraum?
  - Gibt es bereits Show an dem Tag?
  - Verletzt das Constraints? (Lenkzeit, Radius)
   ↓ Falls valide:
ProposalService.create(
  entity="show",
  diff={"date": "2026-05-15" → "2026-05-16"},
  rationale="User-Request via Chat",
)
   ↓
ChatService antwortet:
  "Ich habe einen Vorschlag erstellt, München auf Freitag 16. Mai zu verschieben.
   Das würde die Fahrzeit um 45 min reduzieren. Bestätige in der Karte?"
   ↓
Frontend zeigt ProposedChange-Card inline im Chat
   ↓
User klickt "Akzeptieren"
   ↓
Show.date wird aktualisiert, Route neu berechnet, Karte aktualisiert
```

---

## Sicherheits-Architektur

### 1. Authentifizierung & Autorisierung

- **Supabase Auth** mit JWT
- Frontend: `@supabase/ssr` für SSR-kompatible Session
- Backend: `verify_supabase_jwt()` Dependency in FastAPI
- Single-User-V1: alle Requests benötigen validen JWT, aber keine Org-Level-Checks
- V2-ready: `org_id` und `user_role` bereits in Datenmodell, RLS-Policies in Supabase vorbereitet

### 2. Secrets-Management

- `.env` lokal (gitignored)
- Pre-Commit-Hook: `gitleaks` scannt auf versehentliche Secret-Commits
- Prod-Deployment: Secrets via Hetzner-Environment-Variables (nicht im Repo)

### 3. DSGVO-Compliance

- **Rechtsgrundlage:** Art. 6 Abs. 1 lit. b DSGVO (Vertragserfüllung)
- **Auftragsverarbeiter:** Supabase (AV-Vertrag vorhanden), OpenRouter (AV-Vertrag erforderlich)
- **Daten-Kategorien:** Tour-Daten (Artist-Namen, Crew-Namen, Kontakte bei Venues)
- **Speicherort:** EU (Frankfurt)
- **Retention:** 3 Jahre nach Tour-Ende, dann automatische Löschung (Cron-Job)
- **Audit-Log:** Alle Änderungen werden geloggt (User + Timestamp + Diff)

Vollständige DSGVO-Dokumentation: [`DSGVO_BASELINE.md`](DSGVO_BASELINE.md)

### 4. Rate-Limiting & Cost-Control

- **LLM-Gateway:** Max. 100 Requests/User/Stunde (Redis-basiert)
- **OSRM-API:** Max. 1.000 Matrix-Requests/Tag (lokal unlimitiert)
- **Solver:** Max. 1 paralleler Run pro Tour (Lock in Redis)
- **Cost-Tracking:** Alle LLM-Calls in `llm_calls` Tabelle, Dashboard mit monatlichem Cost-Overview

---

## Deployment-Architektur

### Lokal (Development)

```
Docker Compose Stack:
  - web (Next.js Dev Server)
  - api (FastAPI mit uvicorn --reload)
  - postgres (via Supabase Cloud, kein lokaler Container)
  - redis (Cache + Queue)
  - osrm (DACH-Graph vorberechnet)
  - celery-worker (für async Jobs)
```

### Produktion (Hetzner)

```
Hetzner-Server (CX41: 8 vCPU, 16 GB RAM, 160 GB SSD)
  ↓
Docker Compose Prod Stack:
  - caddy (Reverse Proxy, Auto-TLS via Let's Encrypt)
  - web (Next.js Build, standalone mode)
  - api (FastAPI + gunicorn)
  - redis
  - osrm (DACH-Graph, 2 GB RAM)
  - celery-worker (2 Worker-Prozesse)
  
Supabase Cloud (Frankfurt)
  - Postgres + PostGIS + pgvector
  - Storage für PDFs

GitHub Actions:
  - PR: Lint, Test, Type-Check
  - Main-Merge: Build Docker-Images, push zu Hetzner via SSH
```

Deployment-Doku: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) (wird in Wave 5 erstellt)

---

## Performance-Budget

| Operation | Ziel | Aktuell | Strategie |
|-----------|------|---------|-----------|
| **Seiten-Ladezeit (Dashboard)** | <2 s | TBD | Next.js Server Components, Redis-Cache |
| **Solver-Run (20 Venues)** | <10 s | TBD | OR-Tools Time-Limit, Async mit Progress-Updates |
| **OSRM-Matrix (20×20)** | <500 ms | ~200 ms lokal | Lokal-First, Cloud-Fallback |
| **LLM-Call (Deal-Extraction)** | <8 s | ~5 s (Gemini 2.5 Pro) | Async Job, kein Blocking |
| **Karten-Rendering** | <1 s | TBD | MapLibre mit Vector-Tiles, Lazy-Loading |
| **Chat-Response** | <3 s | TBD | Haiku 4.5 (schnell), Streaming-Response |

---

## Monitoring & Observability

### V1 (Minimal)

- **Logs:** stdout/stderr → Docker Logs → Loki (später)
- **Errors:** Sentry (Frontend + Backend)
- **LLM-Traces:** `llm_calls` Tabelle (manuelles Dashboard in Supabase)
- **Uptime:** Healthcheck-Endpoint `/health` (Caddy prüft alle 30 s)

### V2 (geplant)

- **Langfuse** (Self-Hosted) für LLM-Observability
- **Prometheus + Grafana** für Metriken (API-Latenz, Queue-Length)
- **OpenTelemetry** für Distributed Tracing

---

## Erweiterbarkeit

### Plugin-Architektur (V2+)

Zukünftige Erweiterungen über **Service-Interfaces**:

- `TicketingProvider` Interface → Implementierung für Eventim, Reservix, DICE
- `FinanceExporter` Interface → PDF-Generator für Settlement-Sheets
- `NotificationProvider` Interface → E-Mail, SMS, Push via n8n

### Multi-Region (V2+)

Aktuell: DACH-only (DE, AT, CH)

Für UK/Skandinavien/Benelux:
- Separate OSRM-Graph pro Region (Europa-Graph wäre zu groß)
- Routing-Client wählt automatisch basierend auf Tour-Ländern
- Lenk-/Ruhezeiten-Modul: länderspezifische Constraint-Sets (AETR-Abkommen)

### White-Label (V2+)

Fundament bereits vorhanden:
- `org_id` in allen Tabellen
- RLS-Policies in Supabase vorbereitet
- Theming via Tailwind-Config austauschbar

---

## Technische Schulden (bekannt)

| Bereich | Problem | Geplante Lösung | Wann |
|---------|---------|-----------------|------|
| **OSRM-Preprocessing** | Manueller Download + Build | Automatisiertes Script in `make osrm-update` | V1.1 |
| **Solver-Tests** | Nur Unit-Tests, keine Integration-Tests mit realen Distanzen | Fixtures mit OSRM-Mock | V1.1 |
| **LLM-Retry-Logic** | Hardcoded 3 Versuche | Konfigurierbar pro Task-Typ | V1.2 |
| **Supabase-Migrations** | Keine Rollback-Strategie dokumentiert | `supabase db reset` + Seed-Daten | V1.1 |

---

## Weitere Dokumentation

- **Domain-Glossar:** [`docs/DOMAIN_GLOSSARY.md`](docs/DOMAIN_GLOSSARY.md)
- **LLM-Strategie:** [`docs/LLM_STRATEGY.md`](docs/LLM_STRATEGY.md)
- **Routing-Strategie:** [`docs/ROUTING_STRATEGY.md`](docs/ROUTING_STRATEGY.md)
- **EU-Lenk-/Ruhezeiten:** [`docs/EU_DRIVING_RULES.md`](docs/EU_DRIVING_RULES.md)
- **Datenmodell:** [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md)
- **API-Contract:** [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md)
- **DSGVO:** [`DSGVO_BASELINE.md`](DSGVO_BASELINE.md)
- **Wettbewerbs-Analyse:** [`COMPETITIVE_ANALYSIS.md`](COMPETITIVE_ANALYSIS.md)

---

**Letzte Aktualisierung:** 2026-04-21  
**Version:** 0.1 (Draft)
