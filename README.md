# Touring Client — KI-gestützte Tour-Planungs-Software

Eine vollständig integrierte Plattform für Artist Touring Management in der DACH-Region. Kombiniert KI-basierte Dokumentenanalyse mit mathematischer Route-Optimierung unter realen logistischen Constraints (EU-Lenk-/Ruhezeiten, Radius-Klauseln, Venue-Kapazitäten).

---

## Vision

**Das Problem:**
Bestehende Tour-Management-Tools (Master Tour, Prism.fm) fokussieren auf Schedule-Management, bieten aber keine echte **Route-Optimierung** unter harten Logistik-Constraints und keine **KI-gestützte Dokumenten-Extraktion** aus Venue-PDFs und Tech-Ridern.

**Unsere Lösung:**
- **Mathematical VRP-Solver** (OR-Tools) mit EU-561/2006-Compliance (Lenk-/Ruhezeiten, Hotel-Pflicht, Grenzwartezeiten)
- **LLM-gestützte Deal-Extraktion** aus unstrukturierten PDFs mit Human-in-the-Loop-Validation
- **Externe Events First-Class** — Festivals/Gastauftritte als vollwertige Entities mit Radius-Konflikt-Detection
- **Natural-Language-Chat** als primäre Steuerungs-Schicht (Propose-then-Confirm)
- **DACH-spezifisch** — GEMA-Awareness, Schweiz-Carnet-ATA, deutsche Rechtslage

---

## V1-Scope (aktueller Stand)

✅ **Fundament-Features:**
- Venue-Datenbank mit KI-basierter PDF-Extraktion (Miete, Deals, Curfew, Load-In, Radius-Klauseln)
- Tour-Planung mit Parameter-Tier-System (Gewichtung: Umsatz vs. Auslastung vs. Distanz)
- OR-Tools-Solver für Vehicle Routing Problem mit harten EU-561/2006-Constraints
- OSRM-basiertes Routing (selbst-gehostet oder Cloud-Fallback)
- Interaktive DACH-Karte mit Route-Visualisierung, Radius-Sperrzonen, Fahrzeiten
- External-Events-Management mit Geo-Proximity-Check zu eigenen Tours
- Natural-Language-Chat zur Tour-Manipulation (alle Änderungen gehen durch Propose-then-Confirm)
- Smart Alerts bei Constraint-Violations mit LLM-generierten Lösungsalternativen
- Finance-Basics (Break-Even pro Show, Umsatztracking, Ticket-Sales-Upload)
- Dynamisches Wetter (historisch >14 Tage, Forecast <14 Tage)

🚧 **Out-of-Scope für V1** (kommt in V2):
- Settlement-Sheets / Offer Memos (Finance-Details)
- Ticketing-API-Integration (nur Upload-Parser vorhanden)
- Crew-Management / Per-Diems / Driver-Tracking
- Day-Sheet / Advance-Sheet PDF-Export
- Mobile-Offline-PWA
- Multi-Tenancy (Fundament vorbereitet, aber nicht enforced)

---

## Tech-Stack

| Layer | Technologie | Begründung |
|-------|-------------|-----------|
| **Frontend** | Next.js 15 (App Router) + TypeScript + Tailwind + shadcn/ui | Moderne React-Stack, Server Components |
| **Backend** | Python FastAPI + uv | Standard für KI-Integration + OR-Tools |
| **Database** | Supabase (Postgres + PostGIS + pgvector) | Managed Postgres, DSGVO-Frankfurt, RLS-ready |
| **Auth** | Supabase Auth | JWT-basiert, SSR-kompatibel |
| **Routing** | OSRM (Docker lokal + Stadia Cloud Fallback) | 10–100× schneller als GraphHopper für Matrix-Requests |
| **Solver** | Google OR-Tools (CP-SAT + VRP) | Kostenlos, Open Source, beste VRP-Library |
| **LLM** | OpenRouter-Gateway (Sonnet 4.5 / Haiku 4.5 / Gemini 2.5 Pro) | Tiered Routing, Kosten-Effizienz |
| **Queue** | Redis + Celery | Async-Jobs (Solver, PDF-Parsing, LLM-Calls) |
| **Monorepo** | Turborepo + pnpm | Shared Types zwischen Frontend/Backend |
| **Hosting** | Hetzner (Docker Compose + Caddy) | DSGVO-konform, kostengünstig |

---

## Projekt-Struktur

```
Touring Client/
├── apps/
│   ├── web/              # Next.js 15 Frontend
│   │   ├── app/
│   │   │   ├── (auth)/   # Login/Logout
│   │   │   ├── (dashboard)/  # Hauptanwendung
│   │   │   └── onboarding/
│   │   └── components/   # shadcn/ui + Custom Components
│   └── api/              # FastAPI Backend
│       ├── app/
│       │   ├── routes/   # API Endpoints
│       │   ├── services/ # Business Logic
│       │   ├── llm/      # LLM Gateway
│       │   ├── routing/  # OSRM Client
│       │   └── workers/  # Celery Tasks
│       └── tests/
├── packages/
│   ├── shared-types/     # Generiert aus OpenAPI → TS + Python
│   └── solver/           # OR-Tools VRP-Modul (Python Package)
├── supabase/
│   ├── migrations/       # SQL-Migrations
│   └── seed.sql
├── docs/                 # Architektur, Domain-Glossar, Strategien
├── scripts/
│   ├── backup.sh
│   └── deploy.sh
├── docker-compose.yml    # Lokales Development-Setup
├── docker-compose.prod.yml
├── Makefile              # make up / down / backup
├── .cursorrules          # Cursor AI Coding-Conventions
└── cursor-initial-prompt.json
```

---

## Quickstart (Lokale Entwicklung)

### Voraussetzungen

- **Node.js 20+** + pnpm (`npm install -g pnpm`)
- **Python 3.12+** + uv (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- **Docker Desktop**
- **Supabase CLI** (`brew install supabase/tap/supabase`)
- **Make** (sollte auf macOS vorinstalliert sein)

### Setup

```bash
# 1. Repository klonen
git clone <repo-url>
cd Touring\ Client

# 2. Dependencies installieren
pnpm install
cd apps/api && uv sync && cd ../..

# 3. .env aus .env.example kopieren und Keys eintragen
cp .env.example .env
# Editor öffnen und OPENROUTER_API_KEY, SUPABASE_URL, etc. eintragen

# 4. Supabase-Migrations anwenden (auf Cloud-Projekt)
supabase link --project-ref <dein-projekt-ref>
supabase db push

# 5. OSRM-Daten herunterladen (DACH-Extract ~1.2 GB)
make osrm-download

# 6. Stack starten
make up
```

Die Anwendung läuft dann auf:
- Frontend: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Nützliche Commands

```bash
make up          # Startet alle Services (web, api, redis, osrm)
make down        # Stoppt alle Services
make logs        # Zeigt Logs aller Container
make backup      # Erstellt git bundle + DB-Backup
make test        # Führt Tests aus (Backend + Frontend)
make lint        # Linter + Type-Check
```

---

## Architektur-Highlights

### LLM-Tier-System (Token-Effizienz)

| Task | Modell | Cost (per 1M) | Begründung |
|------|--------|---------------|-----------|
| **Deal-Extraktion aus PDF** | Gemini 2.5 Pro | $1.25 / $10 | Long-Context bis 1M Tokens |
| **Finance-Validierung** | Claude Sonnet 4.5 | $3 / $15 | Höchste Genauigkeit bei Zahlen |
| **Chat / Tour-Manipulation** | Claude Haiku 4.5 | $1 / $5 | Schnell, günstig, Tool-Calling |
| **Geocoding / Kategorisierung** | Gemini Flash 2.5 | $0.30 / $2.50 | Bulk-Operations |

Siehe [`docs/LLM_STRATEGY.md`](docs/LLM_STRATEGY.md) für Details.

### Routing: OSRM statt GraphHopper

**Warum OSRM?**
- Matrix-API (n×n Distanzen) in **Millisekunden** statt Sekunden
- Contraction Hierarchies → vorberechnete Graphen
- GraphHopper Self-Host benötigt 30 min Preprocessing + 5 GB RAM für DACH
- OSRM: 10 min Preprocessing, 2 GB RAM

Start mit **Stadia Maps OSRM Cloud** (EU-Hosting, günstig), später Self-Host auf Hetzner.

Siehe [`docs/ROUTING_STRATEGY.md`](docs/ROUTING_STRATEGY.md).

### Solver: OR-Tools VRP mit EU-561/2006-Compliance

Harte Constraints (unverhandelbar):
- Max. 9h Lenkzeit/Tag (2×/Woche 10h erlaubt)
- 45-min-Pause nach 4,5h Fahrzeit
- 11h tägliche Ruhezeit (reduzierbar auf 9h, max. 3×/Woche)
- 45h wöchentliche Ruhezeit **NICHT im Fahrzeug** → Hotel-Off-Day obligatorisch
- Grenzwartezeiten (Schweiz: +30–60 min für Carnet-ATA-Abfertigung)

Soft Constraints (gewichtet via Parameter-Tier-System):
- Maximaler Umsatz
- Höchste Auslastung
- Minimale Fahrstrecke
- Wochenend-Fokus
- Wunschstädte des Artists

Siehe [`docs/EU_DRIVING_RULES.md`](docs/EU_DRIVING_RULES.md).

### Propose-then-Confirm (Anti-Halluzinations-Policy)

**Bindend für alle LLM-generierten Änderungen:**
1. LLM schreibt nie direkt in die Datenbank
2. Alle Änderungen erzeugen ein `ProposedChange`-Objekt mit:
   - Diff (was ändert sich)
   - Begründung (warum)
   - Confidence Score
3. User sieht Änderung im UI und muss explizit bestätigen
4. Erst nach Confirm wird geschrieben + Audit-Log-Eintrag

Implementiert in: [`apps/api/app/services/proposal_service.py`](apps/api/app/services/proposal_service.py)

### Externe Events als First-Class-Citizens

Festivals, Gastauftritte, Side-Shows sind **keine Notizen**, sondern vollwertige Entities:
- Eigene Tabelle `external_events`
- Geo-Koordinaten + automatischer Proximity-Check zu Tour-Shows
- Radius-Klausel-Conflict-Detection
- GAE-Tracking
- Bewertungs-Matrix 1–10 (lohnt sich das? passt terminlich?)

Proximity-Service berechnet:
- Nächste Tour-Show (Haversine + OSRM-Fahrzeit)
- Zeitliche Überschneidung mit Tour
- Radius-Klausel-Konflikte (blockiert das External Event eigene Shows?)

---

## DSGVO & Security

- **Hosting:** Supabase EU-Frankfurt + Hetzner Deutschland
- **LLM-Provider:** OpenRouter mit AV-Vertrag (Data Processing Agreement)
- **Daten-Klassifizierung:** Tour-Daten = personenbezogen (Artist, Crew, Kontakte)
- **Retention:** 3 Jahre nach Tour-Ende, dann automatische Löschung
- **Verschlüsselung:** at-rest via Supabase, in-transit via TLS
- **Secrets:** `.env` gitignored, Pre-Commit-Hook mit gitleaks
- **Audit-Log:** Alle Änderungen (User + LLM) werden geloggt

Siehe [`DSGVO_BASELINE.md`](DSGVO_BASELINE.md) für Verarbeitungsverzeichnis-Template.

---

## Roadmap

### V1.0 (aktuell in Entwicklung)
- ✅ Alle Core-Features (siehe Scope oben)
- ✅ Lokales Dev-Setup
- ✅ Hetzner-Deploy vorbereitet
- 🚧 E2E-Tests
- 🚧 Dokumentation vollständig

### V1.1 (Q2 2026)
- Crew-Management (Per-Diems, Driver-Tracking)
- Day-Sheet / Advance-Sheet PDF-Export
- GEMA-Tarif-Modul (aktuelle Tarife, automatische Berechnung)

### V1.5 (Q3 2026)
- Ticketing-API-Integration (Eventim, Reservix, DICE)
- Settlement-Sheets als PDF
- Mobile-PWA (Offline-Read für Itinerary)

### V2.0 (Q4 2026)
- Multi-Tenancy (Agency-Modus, mehrere User/Artists)
- Guest-List-Management
- Merch-Tracking
- Hospitality-Rider-Editor

---

## Monetarisierung (grobe Skizze)

| Tier | Preis/Monat | Zielgruppe | Features |
|------|-------------|-----------|----------|
| **Solo** | €29 | Solo-Booker/Manager | 1 User, 3 aktive Touren, 500 LLM-Calls |
| **Agency** | €89 | Kleine Agencies | 5 User, unlimited Touren, 2.500 LLM-Calls |
| **Pro** | €199 | Große Agencies | 15 User, API-Access, 10k LLM-Calls |

**Geschätzte variable Kosten/User/Monat:** ~5–10 € (LLM + Routing + DB)
**Break-Even Solo-Tier:** ~19 € Deckungsbeitrag

Siehe [`MONETIZATION.md`](MONETIZATION.md) für detaillierte Kalkulation.

---

## Contributing

Da Single-User-V1: kein Public-Contributing. Später bei Open-Sourcing:
- Conventional Commits (`feat:`, `fix:`, `chore:`)
- Branch Protection auf `main`, Merges via PR + CI-Check
- Code-Review durch Senior Dev
- Tests pflicht bei neuen Features

---

## Lizenz

**Proprietär** — alle Rechte vorbehalten.  
© 2026 New October / Maximilian Franke

---

## Kontakt & Support

- **Entwickler:** Maximilian Franke
- **Agency:** New October
- **Dokumentation:** [`docs/`](docs/)
- **Issues:** GitHub Issues (nach Open-Sourcing)

---

**Status:** 🚧 **In Entwicklung** (V0.1 → V1.0)  
**Letzte Aktualisierung:** 2026-04-21
