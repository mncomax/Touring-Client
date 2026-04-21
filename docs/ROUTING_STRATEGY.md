# Routing-Strategie — Touring Client

Warum OSRM statt GraphHopper, technische Details, Performance-Vergleiche und Deployment-Optionen.

---

## TL;DR

**Entscheidung:** OSRM (Open Source Routing Machine)  
**Grund:** 10–100× schneller bei Matrix-Requests (kritisch für VRP-Solver)  
**Deployment:** Start mit Cloud-API (Stadia Maps), später Self-Host auf Hetzner  
**Kosten:** Cloud $56/Monat (200k Requests), Self-Host €5.39/Monat (unlimitiert)

---

## Das Problem: Matrix-API ist der Bottleneck

### Was ist eine Matrix-API?

Berechnet **alle Distanzen zwischen allen Punkten** (n×n Matrix).

**Beispiel:** 20 Venues → 20×20 = 400 Distanz-/Zeit-Paare

**Warum kritisch?**  
Der OR-Tools-Solver braucht diese Matrix als Input, um die optimale Route zu berechnen.

### Performance-Anforderungen

| Anzahl Venues | Matrix-Größe | Ziel-Laufzeit |
|---------------|--------------|---------------|
| 10 | 10×10 = 100 | <100 ms |
| 20 | 20×20 = 400 | <500 ms |
| 30 | 30×30 = 900 | <2 s |

**Problem:** GraphHopper schafft das nicht.

---

## OSRM vs. GraphHopper (Benchmark)

### Technischer Vergleich

| Kriterium | OSRM | GraphHopper | Gewinner |
|-----------|------|-------------|----------|
| **Matrix-API (20×20)** | 50–200 ms (lokal) | 2–5 s (lokal) | ✅ OSRM |
| **Single-Route (1000 km)** | 10–50 ms | 50–200 ms | ✅ OSRM |
| **Preprocessing-Zeit (DACH)** | ~10 min | ~30 min | ✅ OSRM |
| **RAM-Bedarf (DACH-Graph)** | 2 GB | 5 GB | ✅ OSRM |
| **Custom-Profiles (Truck, Bike)** | Schwierig | Einfach | ⚠️ GraphHopper |
| **Flexibilität (Runtime-Weights)** | Nein (pre-computed) | Ja (Flexmode) | ⚠️ GraphHopper |
| **Transit-Support (GTFS)** | Nein | Ja | ⚠️ GraphHopper |

**Fazit:** OSRM ist der klare Sieger für **Tour-Routing** (Matrix-Performance), GraphHopper besser für **komplexe Multimodal-Routing** (Transit, Custom-Profiles).

### Benchmark-Quelle

- GitHub-Issue: https://github.com/gis-ops/tutorials/blob/master/general/foss_routing_engines_overview.md
- Reddit r/selfhosted: "OSRM is the king for pure speed" (User-Feedback 2024)

---

## Warum nicht Valhalla?

**Valhalla** (Mapbox/Mapzen-Fork) ist Mittelfeld:
- Schneller als GraphHopper, langsamer als OSRM
- Mehr Features als OSRM (Multimodal, dynamic weights)
- Aber: Matrix-API ist langsamer als OSRM (1–3 s für 20×20)
- Setup ist komplexer (Tile-basiert statt Graph)

**Entscheidung:** OSRM reicht für unseren Use-Case (keine multimodalen Routen, nur Auto/Sprinter/Nightliner).

---

## OSRM-Architektur

### Contraction Hierarchies (CH)

**Kernidee:** Preprocessing berechnet Shortcuts im Straßennetz voraus.

**Beispiel:**
```
Normal: A → B → C → D (4 Nodes)
CH: A → D (1 Shortcut, vorberechnet)
```

**Trade-Off:**
- **Pro:** Extrem schnell zur Laufzeit (ms statt Sekunden)
- **Con:** Kein dynamisches Weight-Ändern (z. B. "meide Autobahn" geht nicht ohne Re-Preprocessing)

**Für uns:** Perfekt, weil wir nur Standard-Auto-Routing brauchen (keine Custom-Weights zur Runtime).

### Preprocessing-Pipeline

```bash
# 1. OSM-Daten herunterladen (Geofabrik: https://download.geofabrik.de/)
wget https://download.geofabrik.de/europe/germany-latest.osm.pbf
wget https://download.geofabrik.de/europe/austria-latest.osm.pbf
wget https://download.geofabrik.de/europe/switzerland-latest.osm.pbf

# 2. Merge (optional, oder einzeln lassen)
osmium merge germany-latest.osm.pbf austria-latest.osm.pbf switzerland-latest.osm.pbf \
  -o dach.osm.pbf

# 3. OSRM-Extract (Straßennetz filtern)
osrm-extract -p /opt/car.lua dach.osm.pbf

# 4. OSRM-Contract (Contraction Hierarchies berechnen)
osrm-contract dach.osrm

# 5. Fertig → OSRM-Server starten
osrm-routed --algorithm=CH dach.osrm
```

**Dauer:** ~10 Minuten auf 4-Core-CPU  
**Output:** `dach.osrm` + `.osrm.hsgr` + `.osrm.names` (~3 GB gesamt)

---

## Deployment-Optionen

### Option 1: OSRM Cloud-API (Stadia Maps)

**Vorteile:**
- Kein Setup, sofort nutzbar
- EU-Hosting verfügbar
- Automatische Updates (OSM-Daten alle 2 Wochen)
- Redundanz / Fallback

**Nachteile:**
- Kosten: $56/Monat (200k Requests), danach $0.00028 pro Request
- Vendor-Lock-in

**Pricing (Stand 2026):**
- Basic-Plan: $56/Monat (200k Requests inklusive)
- Bei 10k Requests/Monat → $56 (Flat)
- Bei 500k Requests/Monat → $56 + $84 = $140

**Stadia Maps Setup:**
```typescript
// Frontend: apps/web/lib/osrm-client.ts
const STADIA_MAPS_API_KEY = process.env.NEXT_PUBLIC_STADIA_MAPS_KEY

async function getRoute(start: [number, number], end: [number, number]) {
  const url = `https://route.stadiamaps.com/route/v1/driving/${start[0]},${start[1]};${end[0]},${end[1]}?api_key=${STADIA_MAPS_API_KEY}`
  const response = await fetch(url)
  return response.json()
}
```

**Empfehlung:** Start hiermit (V1), später Self-Host (V2).

### Option 2: OSRM Self-Hosted (Docker auf Hetzner)

**Vorteile:**
- Unlimitierte Requests
- Niedrige Kosten (€5.39/Monat Hetzner CX21)
- Volle Kontrolle

**Nachteile:**
- Setup-Aufwand (Preprocessing, Updates)
- RAM-Bedarf (2 GB für DACH-Graph)
- Keine automatischen OSM-Updates (manuell alle 3 Monate)

**Docker-Compose-Setup:**

```yaml
# docker-compose.yml
services:
  osrm:
    image: ghcr.io/project-osrm/osrm-backend:latest
    volumes:
      - ./osrm-data:/data
    command: osrm-routed --algorithm=CH /data/dach.osrm
    ports:
      - "5000:5000"
    mem_limit: 2g
```

**Initialer Daten-Download (einmalig):**
```bash
# scripts/osrm-setup.sh
mkdir -p osrm-data && cd osrm-data

# DACH-Daten herunterladen
wget https://download.geofabrik.de/europe/germany-latest.osm.pbf
wget https://download.geofabrik.de/europe/austria-latest.osm.pbf
wget https://download.geofabrik.de/europe/switzerland-latest.osm.pbf

# Merge
osmium merge germany-latest.osm.pbf austria-latest.osm.pbf switzerland-latest.osm.pbf \
  -o dach.osm.pbf

# Extract + Contract (via Docker)
docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-extract -p /opt/car.lua /data/dach.osm.pbf
docker run -t -v "${PWD}:/data" ghcr.io/project-osrm/osrm-backend osrm-contract /data/dach.osrm

# Cleanup
rm *.osm.pbf
```

**Update-Strategie (alle 3 Monate):**
```bash
# Makefile-Target
make osrm-update
# → Download neue OSM-Daten, Re-Preprocessing, Container-Restart
```

### Option 3: Hybrid (Cloud Fallback)

**Best-of-Both:**
- Primär: Self-Hosted OSRM (lokal oder Hetzner)
- Fallback: Stadia Maps Cloud-API (wenn Self-Host down oder überlastet)

**Code (`apps/api/app/routing/osrm_client.py`):**
```python
import os
import httpx

class OSRMClient:
    def __init__(self):
        self.local_url = os.getenv("OSRM_LOCAL_URL", "http://localhost:5000")
        self.cloud_url = "https://route.stadiamaps.com"
        self.cloud_api_key = os.getenv("STADIA_MAPS_API_KEY")
    
    async def calculate_matrix(self, coords: list[tuple[float, float]]) -> dict:
        """
        Berechnet n×n Distanz-/Zeit-Matrix.
        coords: [(lng1, lat1), (lng2, lat2), ...]
        """
        # Coords zu String
        coords_str = ";".join([f"{lng},{lat}" for lng, lat in coords])
        
        try:
            # Versuch 1: Lokaler OSRM
            url = f"{self.local_url}/table/v1/driving/{coords_str}"
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.json()
        
        except Exception as e:
            logger.warning(f"Local OSRM failed, falling back to cloud: {e}")
            
            # Fallback: Stadia Maps
            url = f"{self.cloud_url}/table/v1/driving/{coords_str}?api_key={self.cloud_api_key}"
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.json()
```

**Monitoring:** Tracke Fallback-Rate → wenn >20%, ist Self-Host instabil.

---

## OSRM-API-Referenz

### Table-API (Matrix)

**Request:**
```
GET /table/v1/driving/{coordinates}
```

**Example:**
```
GET /table/v1/driving/13.388860,52.517037;13.397634,52.529407;13.428555,52.523219
```

**Response:**
```json
{
  "code": "Ok",
  "durations": [
    [0, 276.9, 542.3],
    [276.9, 0, 265.4],
    [542.3, 265.4, 0]
  ],
  "distances": [
    [0, 1887, 4027],
    [1887, 0, 2140],
    [4027, 2140, 0]
  ]
}
```

**Limits:**
- Max. Coordinates: 100 (kann via `--max-table-size` erhöht werden, aber Performance leidet)

### Route-API (Single Route)

**Request:**
```
GET /route/v1/driving/{coordinates}?overview=full&geometries=geojson
```

**Response:**
```json
{
  "code": "Ok",
  "routes": [{
    "geometry": {
      "type": "LineString",
      "coordinates": [[13.388860, 52.517037], ...]
    },
    "distance": 1887.3,  // Meter
    "duration": 276.9    // Sekunden
  }]
}
```

**Parameter:**
- `overview=full` → komplette Route (für Karten-Rendering)
- `geometries=geojson` → Format (alternativ: `polyline`)
- `steps=true` → Turn-by-Turn-Navigation (brauchen wir nicht)

---

## Geocoding (Adressen → Koordinaten)

**Problem:** OSRM macht nur Routing, kein Geocoding.

**Lösung:** Nominatim (OpenStreetMap-Geocoder)

**API:**
```
GET https://nominatim.openstreetmap.org/search?q=Kantine+am+Berghain+Berlin&format=json
```

**Response:**
```json
[{
  "lat": "52.5109",
  "lon": "13.4417",
  "display_name": "Kantine am Berghain, ..."
}]
```

**Caching:** Geocoding-Ergebnisse in Postgres cachen (TTL: 1 Jahr).

**Code (`apps/api/app/routing/geocoder.py`):**
```python
import httpx

async def geocode(address: str) -> tuple[float, float] | None:
    """
    Geocoded Adresse zu (lat, lng).
    Returns None wenn nicht gefunden.
    """
    # Check Cache
    cached = check_geocode_cache(address)
    if cached:
        return cached
    
    # Nominatim-Request
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": address,
        "format": "json",
        "limit": 1,
    }
    headers = {
        "User-Agent": "TouringClient/1.0"  # Nominatim erfordert User-Agent
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.get(url, params=params, headers=headers)
        data = response.json()
    
    if not data:
        return None
    
    lat, lng = float(data[0]["lat"]), float(data[0]["lon"])
    
    # Cache speichern
    save_geocode_cache(address, lat, lng)
    
    return (lat, lng)
```

**Rate-Limit:** Nominatim erlaubt 1 Request/Sekunde → bei Bulk-Geocoding: Sleep einbauen.

---

## Performance-Optimierungen

### 1. Reduce Matrix-Size

Wenn User 50 Venues hat, nicht 50×50 Matrix berechnen (teuer + langsam).

**Strategie:**
1. Pre-Filter: Venues mit Radius-Konflikten ausschließen
2. Clustering: Venues nach Region clustern, nur relevante in Matrix
3. Solver-Heuristik: OR-Tools braucht nicht exakte Matrix, Approximation reicht oft

**Code:**
```python
def reduce_venue_pool(all_venues: list[Venue], tour_params: TourParams) -> list[Venue]:
    """
    Reduziert Venue-Pool auf relevante Kandidaten.
    """
    filtered = []
    
    for venue in all_venues:
        # 1. Radius-Klausel-Check
        if has_radius_conflict(venue, tour_params):
            continue
        
        # 2. Kapazitäts-Check
        if venue.capacity < tour_params.min_capacity:
            continue
        
        # 3. Geo-Bounding-Box (DACH-Region)
        if not is_in_dach_region(venue.lat, venue.lng):
            continue
        
        filtered.append(venue)
    
    # Limit auf 30 Venues (OR-Tools-Performance-Grenze)
    if len(filtered) > 30:
        # Sortiere nach Priorität (z. B. Umsatz-Potenzial)
        filtered = sorted(filtered, key=lambda v: v.revenue_potential, reverse=True)[:30]
    
    return filtered
```

### 2. Cache Matrix-Results

Matrix-Berechnung für dieselben Venues wiederverwenden.

**Code:**
```python
import hashlib

def get_matrix_cache_key(coords: list[tuple]) -> str:
    """Generiert Cache-Key aus Koordinaten."""
    coords_str = str(sorted(coords))  # Sortiert für konsistente Keys
    return hashlib.md5(coords_str.encode()).hexdigest()

async def calculate_matrix_cached(coords: list[tuple]) -> dict:
    cache_key = get_matrix_cache_key(coords)
    
    # Check Redis-Cache
    cached = redis_client.get(f"osrm_matrix:{cache_key}")
    if cached:
        return json.loads(cached)
    
    # Berechne neu
    matrix = await osrm_client.calculate_matrix(coords)
    
    # Cache 24h
    redis_client.setex(f"osrm_matrix:{cache_key}", 86400, json.dumps(matrix))
    
    return matrix
```

### 3. Async/Parallel-Requests

Bei mehreren Tours parallel Matrizen berechnen.

```python
import asyncio

async def calculate_all_tour_matrices(tour_ids: list[UUID]) -> dict:
    tasks = [calculate_matrix_for_tour(tour_id) for tour_id in tour_ids]
    results = await asyncio.gather(*tasks)
    return dict(zip(tour_ids, results))
```

---

## Kosten-Vergleich (1 Jahr)

| Szenario | Cloud (Stadia Maps) | Self-Host (Hetzner CX21) | Differenz |
|----------|---------------------|--------------------------|-----------|
| **10k Requests/Monat** | $56 × 12 = $672 | €5.39 × 12 = €64.68 | **Cloud 10× teurer** |
| **50k Requests/Monat** | $56 × 12 = $672 (im Limit) | €64.68 | Cloud 10× teurer |
| **500k Requests/Monat** | $56 + $84 × 12 = $1680 | €64.68 | **Cloud 26× teurer** |

**Break-Even:** Ab ~20k Requests/Monat lohnt Self-Host.  
**V1-Empfehlung:** Cloud (weniger als 20k Requests erwartet).  
**V2-Empfehlung:** Self-Host (bei 50+ Usern definitiv >20k Requests).

---

## Alternativen (nicht gewählt)

### Google Maps Directions API

**Pro:** Battle-Tested, Live-Traffic, beste Daten-Qualität  
**Con:** Teuer ($5 per 1k Requests), Vendor-Lock-in, DSGVO-Problematik (US-Transfer)

### HERE Maps

**Pro:** EU-Hosting, gut bei kommerziellem Routing  
**Con:** Teuer, API-Komplexität

### TomTom

**Pro:** EU-Firma (NL), gut dokumentiert  
**Con:** Teuer, Matrix-API langsamer als OSRM

**Fazit:** Open-Source (OSRM) ist für unseren Use-Case unschlagbar (Kosten + Performance).

---

## Weiterführende Ressourcen

- **OSRM-GitHub:** https://github.com/Project-OSRM/osrm-backend
- **OSRM-API-Docs:** http://project-osrm.org/docs/v5.24.0/api/
- **Stadia Maps:** https://stadiamaps.com/
- **GIS-OPS Tutorial (OSRM vs. GraphHopper):** https://github.com/gis-ops/tutorials/blob/master/general/foss_routing_engines_overview.md
- **Nominatim-API:** https://nominatim.org/release-docs/latest/api/Overview/

---

**Letzte Aktualisierung:** 2026-04-21
