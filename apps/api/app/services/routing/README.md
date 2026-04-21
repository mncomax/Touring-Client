# Routing-Service

Dieser Service bündelt Straßen-Routing (OSRM) und Geocoding (Nominatim / Stadia Maps) für den Touring-Client.

## Architektur

```
┌───────────────┐        ┌──────────────────────┐
│  RoutingClient│──┬───▶│ OSRM self-hosted     │  primär
│               │  │    │ (Docker, Port 5000)  │
│  .route()     │  │    └──────────────────────┘
│  .matrix()    │  │
│  .nearest()   │  └───▶│ Stadia Maps OSRM API │  Fallback
│  .health()    │       └──────────────────────┘
└───────────────┘

┌───────────────┐        ┌──────────────────────┐
│   Geocoder    │───────▶│ Nominatim (public)   │
│   .geocode()  │        │ oder Stadia Pelias   │
│   .reverse()  │        └──────────────────────┘
└───────────────┘
```

### Fallback-Strategie (`RoutingClient`)

- **Self-hosted zuerst**: jede Anfrage geht primär an `OSRM_URL` (default `http://localhost:5000`).
- **Cloud-Fallback** wird aktiviert bei:
  - `httpx.ConnectError`, `ReadTimeout`, `RemoteProtocolError`
  - HTTP 5xx vom Self-Hosted-Backend
- **Kein Fallback** bei HTTP 4xx (Client-Error, z.B. ungültige Coords) oder OSRM `NoRoute`/`NoSegment` → `NoRouteFoundError`.
- Wenn beide Backends ausfallen → `RoutingBackendUnavailableError`.

Das ausgewählte Backend wird via `logger.info("... served by backend=%s ...")` geloggt, damit wir die Cloud-Fallback-Rate monitoren können (siehe `docs/ROUTING_STRATEGY.md`).

## OSRM-Setup

Das OSRM braucht vorverarbeitete OSM-Daten. Ablauf einmalig:

```bash
# DE-only (schneller, ~30 min)
./scripts/osrm-setup.sh

# DACH (DE+AT+CH, benötigt `osmium-tool`, ~60–90 min)
./scripts/osrm-setup.sh --dach
```

Das Script

1. lädt die Extracts von [Geofabrik](https://download.geofabrik.de/) nach `./osrm-data/`,
2. führt `osrm-extract`, `osrm-partition`, `osrm-customize` via Docker aus (MLD-Algorithmus),
3. legt `germany-latest.osrm.*` (bzw. `dach-latest.osrm.*`) ab.

**Hardware-Anforderungen (DE-Extract)**:

- RAM: mind. 8 GB (16 GB empfohlen)
- Disk: ~15 GB
- Dauer: 30–60 Minuten

Danach den Container starten:

```bash
docker compose --profile routing up osrm
```

Für reine Weight-Updates (z.B. neues `car.lua`) reicht:

```bash
./scripts/osrm-update.sh germany-latest
docker compose --profile routing restart osrm
```

## Cloud-Fallback aktivieren

Setze in `.env`:

```dotenv
OSRM_URL=http://localhost:5000
OSRM_CLOUD_FALLBACK_URL=https://route.stadiamaps.com
STADIA_API_KEY=dein_stadia_api_key
```

Der `RoutingClient` schickt dann bei Ausfall automatisch Fallback-Requests an Stadia Maps.
Für V1 ist Cloud-only (ohne Self-Host) ebenfalls erlaubt — dann `OSRM_URL` leer lassen und `OSRM_CLOUD_FALLBACK_URL` setzen.

## Geocoder

Der `Geocoder` nutzt standardmäßig **Nominatim (public)** mit:

- User-Agent `TouringClient/0.1`
- Rate-Limit: 1 Request/Sek. (via `asyncio.Semaphore` + `asyncio.sleep`, wie von Nominatim-Usage-Policy gefordert)
- In-Memory-Cache mit 30 Tagen TTL (wird später durch Redis + DB-Persistenz ersetzt)

Wenn `STADIA_API_KEY` gesetzt ist, wird Stadia Maps (Pelias-Geocoder) genutzt — kein Rate-Limit-Problem, höhere Qualität.

### Usage

```python
from app.services.routing import Geocoder, RoutingClient, RouteRequest, Coordinate

geocoder = Geocoder(stadia_api_key=settings.stadia_api_key or None)
hit = await geocoder.geocode("Astra Kulturhaus, Berlin")
# → GeocodeResult(lat=52.51, lon=13.44, ...)

client = RoutingClient(
    self_hosted_url=settings.osrm_url,
    cloud_fallback_url=settings.osrm_cloud_fallback_url,
    cloud_api_key=settings.stadia_api_key or None,
)
route = await client.route(
    RouteRequest(
        coordinates=[
            Coordinate(lat=52.52, lon=13.405),
            Coordinate(lat=50.94, lon=6.96),
        ]
    )
)
```

## Performance-Erwartungen

| Operation                     | Self-Hosted (lokal) | Cloud (Stadia) |
| ----------------------------- | ------------------- | -------------- |
| Single Route (Berlin → Köln)  | ~50 ms              | 150–400 ms     |
| Matrix 20×20                  | 50–200 ms           | 500 ms–1 s     |
| Matrix 100×100                | ~200 ms             | 2–5 s          |
| Nearest (Snap-to-Road)        | <10 ms              | 100–200 ms     |
| Geocode (Nominatim)           | —                   | 200–800 ms     |
| Geocode (Stadia)              | —                   | 100–300 ms     |

Warum Self-Host so viel schneller ist, siehe `docs/ROUTING_STRATEGY.md` (Contraction Hierarchies / MLD).

## Polyline-Dekodierung

OSRM liefert Routen standardmäßig als [Encoded Polyline](https://developers.google.com/maps/documentation/utilities/polylinealgorithm). Für Rendering im Frontend dekodieren wir später mit dem `polyline`-Package:

```python
import polyline

coords = polyline.decode(route.geometry)
# → [(52.52, 13.405), ...]
```
