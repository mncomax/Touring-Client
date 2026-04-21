# Monorepo-Struktur — Touring Client

Vollständige Ordnerstruktur für das Turborepo-Monorepo mit allen Apps und Packages.

---

## Übersicht

```
Touring Client/
├── apps/
│   ├── web/                 # Next.js 15 Frontend
│   └── api/                 # FastAPI Backend
├── packages/
│   ├── shared-types/        # Generierte TS-Types aus OpenAPI
│   └── solver/              # OR-Tools Python-Package
├── supabase/
│   ├── migrations/          # SQL-Migrations
│   └── seed.sql             # Test-Daten
├── docs/                    # Projekt-Dokumentation
├── scripts/                 # Helper-Scripts
├── .github/workflows/       # CI/CD
├── docker-compose.yml       # Lokale Dev-Umgebung
├── turbo.json               # Turborepo-Config
├── pnpm-workspace.yaml      # pnpm-Workspaces
├── .cursorrules             # Cursor AI Regeln
├── .gitignore
├── .env.example
├── Makefile
└── README.md
```

---

## Vollständige Struktur (mit allen Dateien)

```
Touring Client/
├── apps/
│   ├── web/
│   │   ├── app/
│   │   │   ├── (auth)/
│   │   │   │   ├── login/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── layout.tsx
│   │   │   ├── (dashboard)/
│   │   │   │   ├── layout.tsx
│   │   │   │   ├── page.tsx              # Dashboard-Übersicht
│   │   │   │   ├── tours/
│   │   │   │   │   ├── page.tsx          # Tour-Liste
│   │   │   │   │   ├── [id]/
│   │   │   │   │   │   ├── page.tsx      # Tour-Detail
│   │   │   │   │   │   └── plan/
│   │   │   │   │   │       └── page.tsx  # Tour-Planner (Karte + Solver)
│   │   │   │   │   └── new/
│   │   │   │   │       └── page.tsx      # Neue Tour erstellen
│   │   │   │   ├── venues/
│   │   │   │   │   ├── page.tsx          # Venue-Liste
│   │   │   │   │   ├── [id]/
│   │   │   │   │   │   └── page.tsx      # Venue-Detail
│   │   │   │   │   └── new/
│   │   │   │   │       └── page.tsx
│   │   │   │   ├── external-events/
│   │   │   │   │   ├── page.tsx
│   │   │   │   │   ├── [id]/
│   │   │   │   │   │   └── page.tsx
│   │   │   │   │   └── new/
│   │   │   │   │       └── page.tsx
│   │   │   │   ├── documents/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── settings/
│   │   │   │       └── page.tsx
│   │   │   ├── onboarding/
│   │   │   │   └── page.tsx
│   │   │   ├── layout.tsx
│   │   │   ├── globals.css
│   │   │   └── providers.tsx
│   │   ├── components/
│   │   │   ├── ui/                       # shadcn/ui Components
│   │   │   │   ├── button.tsx
│   │   │   │   ├── card.tsx
│   │   │   │   ├── dialog.tsx
│   │   │   │   ├── input.tsx
│   │   │   │   ├── table.tsx
│   │   │   │   ├── badge.tsx
│   │   │   │   ├── tabs.tsx
│   │   │   │   ├── sheet.tsx
│   │   │   │   ├── toast.tsx
│   │   │   │   └── form.tsx
│   │   │   ├── chat/
│   │   │   │   ├── chat-panel.tsx        # Floating Chat-UI
│   │   │   │   ├── message.tsx
│   │   │   │   └── proposed-change-card.tsx
│   │   │   ├── map/
│   │   │   │   ├── tour-map.tsx          # Haupt-Karten-Component
│   │   │   │   ├── venue-marker.tsx
│   │   │   │   ├── route-layer.tsx
│   │   │   │   └── radius-overlay.tsx
│   │   │   ├── widgets/
│   │   │   │   ├── finance/
│   │   │   │   │   ├── break-even-card.tsx
│   │   │   │   │   ├── budget-tracker.tsx
│   │   │   │   │   └── ticket-sales-widget.tsx
│   │   │   │   ├── weather/
│   │   │   │   │   └── weather-widget.tsx
│   │   │   │   └── llm-quota-widget.tsx
│   │   │   ├── dashboard/
│   │   │   │   ├── sidebar.tsx
│   │   │   │   ├── topbar.tsx
│   │   │   │   └── tour-selector.tsx
│   │   │   └── tours/
│   │   │       ├── tour-planner.tsx
│   │   │       ├── parameter-panel.tsx
│   │   │       └── timeline.tsx
│   │   ├── lib/
│   │   │   ├── api-client.ts             # Generated from OpenAPI
│   │   │   ├── supabase.ts               # Supabase Client (SSR)
│   │   │   ├── osrm-client.ts
│   │   │   └── utils.ts
│   │   ├── hooks/
│   │   │   ├── use-tours.ts
│   │   │   ├── use-venues.ts
│   │   │   └── use-chat.ts
│   │   ├── public/
│   │   │   └── favicon.ico
│   │   ├── .env.local                    # Gitignored
│   │   ├── .env.example
│   │   ├── next.config.js
│   │   ├── tailwind.config.ts
│   │   ├── tsconfig.json
│   │   ├── package.json
│   │   └── components.json               # shadcn/ui Config
│   │
│   └── api/
│       ├── app/
│       │   ├── main.py                   # FastAPI App-Entry
│       │   ├── config.py                 # Env-Vars
│       │   ├── dependencies/
│       │   │   ├── auth.py               # JWT-Verifikation
│       │   │   └── supabase.py           # Supabase-Client
│       │   ├── routes/
│       │   │   ├── tours.py
│       │   │   ├── venues.py
│       │   │   ├── shows.py
│       │   │   ├── external_events.py
│       │   │   ├── documents.py
│       │   │   ├── jobs.py
│       │   │   ├── chat.py
│       │   │   ├── proposals.py
│       │   │   └── alerts.py
│       │   ├── services/
│       │   │   ├── tour_service.py
│       │   │   ├── venue_service.py
│       │   │   ├── show_service.py
│       │   │   ├── external_event_service.py
│       │   │   ├── document_service.py
│       │   │   ├── deal_extraction_service.py
│       │   │   ├── proposal_service.py
│       │   │   ├── alert_service.py
│       │   │   ├── chat_service.py
│       │   │   ├── finance_service.py
│       │   │   └── weather_service.py
│       │   ├── repositories/
│       │   │   ├── tour_repository.py
│       │   │   ├── venue_repository.py
│       │   │   ├── show_repository.py
│       │   │   ├── external_event_repository.py
│       │   │   ├── document_repository.py
│       │   │   └── proposal_repository.py
│       │   ├── llm/
│       │   │   ├── openrouter_client.py
│       │   │   ├── task_router.py
│       │   │   ├── structured_output.py
│       │   │   ├── confidence.py
│       │   │   ├── cost_tracker.py
│       │   │   ├── llm_gateway.py
│       │   │   └── schemas/
│       │   │       ├── deal_extraction_schema.py
│       │   │       └── chat_tool_schema.py
│       │   ├── routing/
│       │   │   ├── osrm_client.py
│       │   │   └── geocoder.py
│       │   ├── workers/
│       │   │   ├── celery_app.py
│       │   │   └── tasks/
│       │   │       ├── solver_tasks.py
│       │   │       ├── document_tasks.py
│       │   │       ├── llm_tasks.py
│       │   │       └── proximity_tasks.py
│       │   ├── models/
│       │   │   ├── tour.py               # Pydantic Models
│       │   │   ├── venue.py
│       │   │   ├── show.py
│       │   │   └── ...
│       │   └── utils/
│       │       ├── logging.py
│       │       └── validation.py
│       ├── tests/
│       │   ├── test_tours.py
│       │   ├── test_venues.py
│       │   ├── test_llm_gateway.py
│       │   └── test_solver.py
│       ├── .env                          # Gitignored
│       ├── .env.example
│       ├── pyproject.toml                # uv-Config
│       ├── uv.lock
│       └── openapi.yaml                  # API-Spec (Source of Truth)
│
├── packages/
│   ├── shared-types/
│   │   ├── src/
│   │   │   └── index.ts                  # Generiert via openapi-typescript
│   │   ├── tsconfig.json
│   │   ├── package.json
│   │   └── turbo.json
│   │
│   └── solver/
│       ├── solver/
│       │   ├── __init__.py
│       │   ├── adapter.py                # SolverAdapter Interface
│       │   ├── ortools_solver.py         # OR-Tools Implementation
│       │   ├── constraint_builder.py     # EU-561/2006 Constraints
│       │   └── models.py                 # ProblemDefinition, Solution
│       ├── tests/
│       │   ├── test_solver.py
│       │   └── test_constraints.py
│       ├── pyproject.toml
│       ├── uv.lock
│       └── README.md
│
├── supabase/
│   ├── migrations/
│   │   ├── 20260421_001_initial_schema.sql
│   │   ├── 20260421_002_rls_policies.sql
│   │   ├── 20260421_003_postgis_setup.sql
│   │   ├── 20260421_004_functions.sql
│   │   └── 20260421_005_seed.sql
│   ├── seed.sql
│   └── config.toml
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── LLM_STRATEGY.md
│   ├── ROUTING_STRATEGY.md
│   ├── EU_DRIVING_RULES.md
│   ├── DATA_MODEL.md
│   ├── DOMAIN_GLOSSARY.md
│   ├── MONOREPO_STRUCTURE.md          # Diese Datei
│   ├── BACKUP_STRATEGY.md
│   ├── API_CONTRACT.md
│   └── DEPLOYMENT.md                  # Wave 5
│
├── scripts/
│   ├── backup.sh                      # Nightly Backup-Script
│   ├── restore.sh
│   ├── osrm-setup.sh                  # OSRM-Daten-Download + Preprocessing
│   ├── osrm-update.sh
│   └── deploy.sh                      # Hetzner-Deploy (Wave 5)
│
├── .github/
│   └── workflows/
│       ├── ci.yml                     # Lint, Test, Type-Check auf PR
│       ├── security.yml               # Gitleaks, npm audit, safety
│       └── deploy.yml                 # Deploy zu Hetzner (Wave 5)
│
├── docker-compose.yml                 # Lokale Dev-Umgebung
├── docker-compose.prod.yml            # Prod-Deployment (Wave 5)
├── Dockerfile.web                     # Next.js-Build
├── Dockerfile.api                     # FastAPI-Build
│
├── turbo.json                         # Turborepo-Config
├── pnpm-workspace.yaml                # pnpm-Workspaces
├── .cursorrules                       # Cursor AI Regeln
├── cursor-initial-prompt.json         # Cursor-Briefing
│
├── .gitignore
├── .env.example
├── Makefile
│
├── README.md
├── ARCHITECTURE.md                    # Kopie, Top-Level für Sichtbarkeit
├── COMPETITIVE_ANALYSIS.md
├── DSGVO_BASELINE.md
├── MONETIZATION.md
└── SECURITY.md
```

---

## Paket-Dependencies

### Root (`package.json`)

```json
{
  "name": "touring-client",
  "private": true,
  "workspaces": [
    "apps/*",
    "packages/*"
  ],
  "scripts": {
    "dev": "turbo run dev",
    "build": "turbo run build",
    "test": "turbo run test",
    "lint": "turbo run lint",
    "format": "prettier --write \"**/*.{ts,tsx,js,jsx,json,md}\""
  },
  "devDependencies": {
    "turbo": "^2.0.0",
    "prettier": "^3.0.0",
    "@commitlint/cli": "^18.0.0",
    "@commitlint/config-conventional": "^18.0.0",
    "husky": "^9.0.0",
    "gitleaks": "^8.18.0"
  }
}
```

### `apps/web/package.json`

```json
{
  "name": "web",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint",
    "typecheck": "tsc --noEmit"
  },
  "dependencies": {
    "next": "15.0.3",
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "@supabase/ssr": "^0.5.0",
    "@supabase/supabase-js": "^2.45.0",
    "maplibre-gl": "^4.0.0",
    "react-markdown": "^9.0.0",
    "@radix-ui/react-*": "^1.0.0",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.0.0",
    "tailwind-merge": "^2.0.0",
    "lucide-react": "^0.400.0",
    "zustand": "^4.5.0"
  },
  "devDependencies": {
    "@types/node": "^20.0.0",
    "@types/react": "^19.0.0",
    "@types/react-dom": "^19.0.0",
    "typescript": "^5.5.0",
    "tailwindcss": "^3.4.0",
    "postcss": "^8.4.0",
    "autoprefixer": "^10.4.0",
    "eslint": "^9.0.0",
    "eslint-config-next": "15.0.3"
  }
}
```

### `apps/api/pyproject.toml`

```toml
[project]
name = "api"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.32.0",
    "pydantic>=2.9.0",
    "pydantic-settings>=2.5.0",
    "supabase>=2.9.0",
    "openai>=1.50.0",  # OpenRouter-kompatibel
    "httpx>=0.27.0",
    "celery>=5.4.0",
    "redis>=5.1.0",
    "pypdf2>=3.0.0",
    "pytesseract>=0.3.10",
    "ortools>=9.11.0",
    "slowapi>=0.1.9",
    "tenacity>=9.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "pytest-cov>=5.0.0",
    "safety>=3.2.0",
    "mypy>=1.11.0",
    "ruff>=0.6.0",
]

[tool.uv]
dev-dependencies = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
]

[tool.ruff]
line-length = 100
target-version = "py312"
```

---

## Turborepo-Config (`turbo.json`)

```json
{
  "$schema": "https://turbo.build/schema.json",
  "tasks": {
    "build": {
      "dependsOn": ["^build"],
      "outputs": [".next/**", "dist/**", "build/**"]
    },
    "dev": {
      "cache": false,
      "persistent": true
    },
    "lint": {
      "dependsOn": ["^lint"]
    },
    "test": {
      "dependsOn": ["^build"],
      "outputs": ["coverage/**"]
    },
    "typecheck": {
      "dependsOn": ["^build"]
    }
  }
}
```

---

## pnpm-Workspaces (`pnpm-workspace.yaml`)

```yaml
packages:
  - "apps/*"
  - "packages/*"
```

---

## Docker Compose (Lokal)

```yaml
# docker-compose.yml
version: "3.9"

services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data

  osrm:
    image: ghcr.io/project-osrm/osrm-backend:latest
    volumes:
      - ./osrm-data:/data
    command: osrm-routed --algorithm=CH /data/dach.osrm
    ports:
      - "5000:5000"
    mem_limit: 2g

  api:
    build:
      context: ./apps/api
      dockerfile: ../../Dockerfile.api
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - redis
      - osrm
    volumes:
      - ./apps/api:/app
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  celery-worker:
    build:
      context: ./apps/api
      dockerfile: ../../Dockerfile.api
    env_file:
      - .env
    depends_on:
      - redis
    command: celery -A app.workers.celery_app worker --loglevel=info

  web:
    build:
      context: ./apps/web
      dockerfile: ../../Dockerfile.web
    ports:
      - "3000:3000"
    env_file:
      - .env
    depends_on:
      - api
    volumes:
      - ./apps/web:/app
      - /app/node_modules
      - /app/.next
    command: pnpm dev

volumes:
  redis-data:
```

---

## Makefile

```makefile
.PHONY: help up down logs backup osrm-download osrm-update test lint

help:
	@echo "Touring Client — Make Commands"
	@echo ""
	@echo "  make up              Start all services (docker-compose)"
	@echo "  make down            Stop all services"
	@echo "  make logs            Show logs"
	@echo "  make backup          Create git bundle + DB backup"
	@echo "  make osrm-download   Download OSRM DACH-Data"
	@echo "  make osrm-update     Update OSRM data (quarterly)"
	@echo "  make test            Run all tests"
	@echo "  make lint            Run linters"

up:
	docker-compose up -d

down:
	docker-compose down

logs:
	docker-compose logs -f

backup:
	./scripts/backup.sh

osrm-download:
	./scripts/osrm-setup.sh

osrm-update:
	./scripts/osrm-update.sh

test:
	turbo run test

lint:
	turbo run lint
	cd apps/api && uv run ruff check .
```

---

## .gitignore

```
# Dependencies
node_modules/
.pnp
.pnp.js

# Python
__pycache__/
*.py[cod]
*$py.class
.venv/
venv/
.uv/

# Environment
.env
.env.local
.env.production
.env.*.local

# Next.js
.next/
out/
build/

# Logs
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*
pnpm-debug.log*

# OS
.DS_Store
Thumbs.db

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Supabase
.branches/
.temp/

# OSRM
osrm-data/*.osm.pbf
osrm-data/*.osrm
osrm-data/*.osrm.*

# Backups
*.bundle
*.sql.gz
*.sql.gz.gpg

# Turbo
.turbo/

# Testing
coverage/
.pytest_cache/
```

---

**Letzte Aktualisierung:** 2026-04-21
