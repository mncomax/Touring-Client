# API-Contract — Touring Client

OpenAPI-basierte API-Spezifikation als Single Source of Truth zwischen Frontend und Backend.

---

## Konzept

**OpenAPI-First Development:**
1. API wird als `openapi.yaml` definiert (manuell oder via Tool)
2. TypeScript-Types werden generiert (`openapi-typescript`)
3. Pydantic-Models werden aus Spec generiert (oder vice-versa)
4. Frontend nutzt generierte Types → 100% Type-Safety
5. Backend implementiert Endpoints nach Spec
6. API-Docs werden automatisch generiert (FastAPI `/docs`)

**Vorteile:**
- Keine Typen-Duplikation
- Frontend kennt alle Endpoints + Schemas
- Breaking Changes werden zur Compile-Zeit erkannt
- API-Dokumentation ist immer aktuell

---

## OpenAPI-Spec-Struktur

**Datei:** `apps/api/openapi.yaml`

```yaml
openapi: 3.1.0
info:
  title: Touring Client API
  version: 0.1.0
  description: KI-gestützte Tour-Planungs-Software für Artist Management

servers:
  - url: http://localhost:8000
    description: Lokale Entwicklung
  - url: https://api.touring-client.app
    description: Produktion (V2)

tags:
  - name: tours
    description: Tour-Management
  - name: venues
    description: Venue-Management
  - name: shows
    description: Show-Management
  - name: external-events
    description: Externe Events (Festivals, Gastauftritte)
  - name: documents
    description: Dokumenten-Upload und -Verwaltung
  - name: jobs
    description: Async-Job-Status
  - name: chat
    description: Natural-Language-Chat
  - name: proposals
    description: ProposedChange-System
  - name: alerts
    description: Smart-Alerts

components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
      description: Supabase JWT aus Auth-Flow

security:
  - BearerAuth: []

paths:
  # Tours
  /tours:
    get:
      tags: [tours]
      summary: List all tours
      parameters:
        - name: status
          in: query
          schema:
            type: string
            enum: [draft, planning, confirmed, ongoing, completed]
      responses:
        '200':
          description: List of tours
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: '#/components/schemas/Tour'
    
    post:
      tags: [tours]
      summary: Create new tour
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateTourRequest'
      responses:
        '201':
          description: Tour created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Tour'
  
  /tours/{id}:
    get:
      tags: [tours]
      summary: Get tour by ID
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        '200':
          description: Tour details
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Tour'
        '404':
          $ref: '#/components/responses/NotFound'
    
    put:
      tags: [tours]
      summary: Update tour
      # ... (analog)
    
    delete:
      tags: [tours]
      summary: Delete tour
      # ...
  
  /tours/{id}/solve:
    post:
      tags: [tours]
      summary: Trigger VRP-Solver for tour
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        '202':
          description: Solver job started
          content:
            application/json:
              schema:
                type: object
                properties:
                  job_id:
                    type: string
                    format: uuid
                  status:
                    type: string
                    enum: [pending]
  
  # Venues
  /venues:
    get:
      tags: [venues]
      summary: List all venues
      parameters:
        - name: city
          in: query
          schema:
            type: string
        - name: country
          in: query
          schema:
            type: string
            enum: [DE, AT, CH]
      responses:
        '200':
          description: List of venues
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: '#/components/schemas/Venue'
    
    post:
      tags: [venues]
      summary: Create new venue
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateVenueRequest'
      responses:
        '201':
          description: Venue created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Venue'
  
  # Shows
  /shows:
    get:
      tags: [shows]
      summary: List all shows
      parameters:
        - name: tour_id
          in: query
          schema:
            type: string
            format: uuid
      responses:
        '200':
          description: List of shows
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: '#/components/schemas/Show'
  
  # External Events
  /external-events:
    get:
      tags: [external-events]
      # ...
    post:
      tags: [external-events]
      # ...
  
  /external-events/{id}/proximity:
    get:
      tags: [external-events]
      summary: Calculate proximity to tours
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        '200':
          description: Proximity data
          content:
            application/json:
              schema:
                type: object
                properties:
                  nearest_show:
                    $ref: '#/components/schemas/Show'
                  distance_km:
                    type: number
                  driving_time_minutes:
                    type: number
                  radius_conflicts:
                    type: array
                    items:
                      $ref: '#/components/schemas/RadiusConflict'
  
  # Documents
  /documents:
    get:
      tags: [documents]
      # ...
    
    post:
      tags: [documents]
      summary: Upload document
      requestBody:
        required: true
        content:
          multipart/form-data:
            schema:
              type: object
              properties:
                file:
                  type: string
                  format: binary
                document_type:
                  type: string
                  enum: [venue_contract, tech_rider, ticketing_report, other]
                related_entity_type:
                  type: string
                related_entity_id:
                  type: string
                  format: uuid
      responses:
        '201':
          description: Document uploaded
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Document'
  
  # Deal Extraction
  /deal-extractions/{id}/confirm:
    put:
      tags: [documents]
      summary: Confirm extracted deal data
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                confirmed_data:
                  type: object
                venue_id:
                  type: string
                  format: uuid
      responses:
        '200':
          description: Deal confirmed, venue updated
  
  # Jobs
  /jobs/{id}:
    get:
      tags: [jobs]
      summary: Get job status
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        '200':
          description: Job status
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Job'
  
  # Chat
  /chat/message:
    post:
      tags: [chat]
      summary: Send chat message
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                message:
                  type: string
                tour_id:
                  type: string
                  format: uuid
                  description: Optional context
      responses:
        '200':
          description: Chat response
          content:
            application/json:
              schema:
                type: object
                properties:
                  message:
                    type: string
                  proposed_changes:
                    type: array
                    items:
                      $ref: '#/components/schemas/ProposedChange'
  
  # Proposals
  /proposals/{id}/accept:
    put:
      tags: [proposals]
      summary: Accept proposed change
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      responses:
        '200':
          description: Change applied
  
  /proposals/{id}/reject:
    put:
      tags: [proposals]
      summary: Reject proposed change
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: string
            format: uuid
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                reason:
                  type: string
      responses:
        '200':
          description: Change rejected
  
  # Alerts
  /alerts:
    get:
      tags: [alerts]
      summary: Get all alerts for tours
      parameters:
        - name: tour_id
          in: query
          schema:
            type: string
            format: uuid
        - name: status
          in: query
          schema:
            type: string
            enum: [open, acknowledged, resolved, ignored]
      responses:
        '200':
          description: List of alerts
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: '#/components/schemas/Alert'

# Schemas (gekürzt, vollständige Version würde alle Felder enthalten)
components:
  schemas:
    Tour:
      type: object
      properties:
        id:
          type: string
          format: uuid
        user_id:
          type: string
          format: uuid
        name:
          type: string
        artist:
          type: string
        start_date:
          type: string
          format: date
        end_date:
          type: string
          format: date
        transport_mode:
          type: string
          enum: [pkw, sprinter, nightliner]
        travel_party_size:
          type: integer
          minimum: 1
        has_double_driver:
          type: boolean
        goal:
          type: string
          enum: [max_revenue, max_utilization, min_distance, promo_focus]
        constraint_weights:
          type: object
        status:
          type: string
          enum: [draft, planning, confirmed, ongoing, completed]
        created_at:
          type: string
          format: date-time
        updated_at:
          type: string
          format: date-time
      required:
        - id
        - name
        - artist
        - start_date
        - end_date
        - transport_mode
    
    CreateTourRequest:
      type: object
      properties:
        name:
          type: string
        artist:
          type: string
        start_date:
          type: string
          format: date
        end_date:
          type: string
          format: date
        transport_mode:
          type: string
          enum: [pkw, sprinter, nightliner]
        travel_party_size:
          type: integer
          default: 1
      required:
        - name
        - artist
        - start_date
        - end_date
        - transport_mode
    
    Venue:
      type: object
      properties:
        id:
          type: string
          format: uuid
        name:
          type: string
        address:
          type: string
        city:
          type: string
        country:
          type: string
          enum: [DE, AT, CH]
        lat:
          type: number
          format: float
        lng:
          type: number
          format: float
        capacity:
          type: integer
        rent_amount:
          type: number
        door_deal_artist_percentage:
          type: number
        curfew:
          type: string
          format: time
        radius_clause_km:
          type: integer
        rating:
          type: integer
          minimum: 1
          maximum: 10
        # ... (weitere Felder siehe DATA_MODEL.md)
    
    Show:
      type: object
      properties:
        id:
          type: string
          format: uuid
        tour_id:
          type: string
          format: uuid
        venue_id:
          type: string
          format: uuid
        date:
          type: string
          format: date
        status:
          type: string
          enum: [tentative, confirmed, cancelled]
        is_off_day:
          type: boolean
    
    Document:
      type: object
      properties:
        id:
          type: string
          format: uuid
        filename:
          type: string
        storage_path:
          type: string
        document_type:
          type: string
        extraction_status:
          type: string
          enum: [pending, success, failed]
        uploaded_at:
          type: string
          format: date-time
    
    Job:
      type: object
      properties:
        id:
          type: string
          format: uuid
        type:
          type: string
        status:
          type: string
          enum: [pending, running, success, failed]
        result:
          type: object
        error:
          type: string
        started_at:
          type: string
          format: date-time
        completed_at:
          type: string
          format: date-time
    
    ProposedChange:
      type: object
      properties:
        id:
          type: string
          format: uuid
        source:
          type: string
          enum: [chat, alert, solver]
        entity_type:
          type: string
        entity_id:
          type: string
          format: uuid
        diff:
          type: object
        rationale:
          type: string
        confidence:
          type: number
          minimum: 0
          maximum: 1
        status:
          type: string
          enum: [pending, accepted, rejected]
    
    Alert:
      type: object
      properties:
        id:
          type: string
          format: uuid
        tour_id:
          type: string
          format: uuid
        type:
          type: string
        severity:
          type: string
          enum: [info, warning, error]
        message:
          type: string
        proposed_solutions:
          type: array
          items:
            type: object
        status:
          type: string
          enum: [open, acknowledged, resolved, ignored]
    
    RadiusConflict:
      type: object
      properties:
        venue_id:
          type: string
          format: uuid
        venue_name:
          type: string
        distance_km:
          type: number
        radius_clause_km:
          type: integer
        days_before:
          type: integer
        days_after:
          type: integer
  
  responses:
    NotFound:
      description: Resource not found
      content:
        application/json:
          schema:
            type: object
            properties:
              detail:
                type: string
                example: "Tour not found"
    
    Unauthorized:
      description: Unauthorized
      content:
        application/json:
          schema:
            type: object
            properties:
              detail:
                type: string
                example: "Invalid or expired token"
    
    ValidationError:
      description: Validation error
      content:
        application/json:
          schema:
            type: object
            properties:
              detail:
                type: array
                items:
                  type: object
                  properties:
                    loc:
                      type: array
                    msg:
                      type: string
                    type:
                      type: string
```

---

## Type-Generation

### Frontend (TypeScript)

**Tool:** `openapi-typescript`

**Installation:**
```bash
cd packages/shared-types
pnpm add -D openapi-typescript
```

**package.json-Script:**
```json
{
  "scripts": {
    "generate": "openapi-typescript ../../apps/api/openapi.yaml -o src/index.ts"
  }
}
```

**Usage im Frontend:**
```typescript
import type { paths, components } from '@touring-client/shared-types'

type Tour = components['schemas']['Tour']
type CreateTourRequest = components['schemas']['CreateTourRequest']
type ToursListResponse = paths['/tours']['get']['responses']['200']['content']['application/json']

// API-Client (type-safe)
const getTours = async (): Promise<Tour[]> => {
  const response = await fetch('/api/tours', {
    headers: { Authorization: `Bearer ${token}` }
  })
  return response.json() // TypeScript kennt Return-Type
}
```

### Backend (Python/Pydantic)

**Zwei Optionen:**

**Option A: Pydantic → OpenAPI (generieren)**
```python
# In FastAPI-App
app = FastAPI(
    title="Touring Client API",
    version="0.1.0"
)

# Pydantic-Models definieren
class Tour(BaseModel):
    id: UUID
    name: str
    artist: str
    # ...

# FastAPI generiert automatisch OpenAPI-Spec
# Export via:
import json
with open("openapi.yaml", "w") as f:
    f.write(json.dumps(app.openapi()))
```

**Option B: OpenAPI → Pydantic (generieren via Tool)**
```bash
# datamodel-codegen (generiert Pydantic aus OpenAPI)
pip install datamodel-code-generator
datamodel-codegen --input openapi.yaml --output models.py
```

**Empfehlung:** Option A (Pydantic first), da FastAPI-native. OpenAPI wird automatisch generiert bei `/openapi.json`.

---

## API-Docs (automatisch)

FastAPI generiert automatisch interaktive Docs:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

**Customization:**
```python
app = FastAPI(
    title="Touring Client API",
    description="KI-gestützte Tour-Planungs-Software",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)
```

---

## Versioning-Strategie

**V1:** `/api/v1/tours`  
**V2:** `/api/v2/tours` (Breaking Changes)

**Implementation:**
```python
from fastapi import APIRouter

v1_router = APIRouter(prefix="/api/v1")
v2_router = APIRouter(prefix="/api/v2")

v1_router.include_router(tours_router_v1, prefix="/tours")
v2_router.include_router(tours_router_v2, prefix="/tours")

app.include_router(v1_router)
app.include_router(v2_router)
```

**Für V1:** Kein Versioning nötig, später bei Breaking Changes einfügen.

---

**Letzte Aktualisierung:** 2026-04-21
