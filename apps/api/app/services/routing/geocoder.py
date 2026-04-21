"""Geocoding-Service (Nominatim default, optional Stadia Maps)."""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Any, Literal

import httpx

from .exceptions import GeocodingError
from .schemas import GeocodeResult

logger = logging.getLogger(__name__)

NOMINATIM_BASE_URL = "https://nominatim.openstreetmap.org"
STADIA_GEOCODER_BASE_URL = "https://api.stadiamaps.com/geocoding/v1"
USER_AGENT = "TouringClient/0.1 (+https://touring-client.local)"

GeocoderProvider = Literal["nominatim", "stadia"]
CACHE_TTL_SECONDS = 30 * 24 * 3600  # 30 Tage


@dataclass
class _CacheEntry:
    value: GeocodeResult | None
    expires_at: float


class Geocoder:
    """Async Geocoder mit In-Memory-Caching + Rate-Limit.

    Default-Provider: Nominatim (public OSM). Respektvoll behandeln:
      - 1 req/sec (Nominatim-Usage-Policy)
      - User-Agent setzen
    Wenn `stadia_api_key` gesetzt ist, wird Stadia Maps als Provider verwendet
    (kommerzielles Hosting, kein eigenes Rate-Limit nötig, aber wir lassen es aus Vorsicht drin).
    """

    def __init__(
        self,
        stadia_api_key: str | None = None,
        provider: GeocoderProvider | None = None,
        rate_limit_per_sec: float = 1.0,
        user_agent: str = USER_AGENT,
        timeout_s: float = 10.0,
    ) -> None:
        self.stadia_api_key = stadia_api_key or None
        self.provider: GeocoderProvider = provider or (
            "stadia" if self.stadia_api_key else "nominatim"
        )
        self.rate_limit_per_sec = rate_limit_per_sec
        self.user_agent = user_agent
        self.timeout_s = timeout_s

        self._semaphore = asyncio.Semaphore(1)
        self._last_request_ts: float = 0.0
        self._cache: dict[str, _CacheEntry] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    async def geocode(self, query: str, country: str = "de") -> GeocodeResult | None:
        cache_key = f"fwd::{self.provider}::{country}::{query.strip().lower()}"
        if (hit := self._cache_get(cache_key)) is not None:
            return hit.value

        if self.provider == "stadia":
            result = await self._geocode_stadia(query, country)
        else:
            result = await self._geocode_nominatim(query, country)

        self._cache_put(cache_key, result)
        return result

    async def reverse(self, lat: float, lon: float) -> GeocodeResult | None:
        cache_key = f"rev::{self.provider}::{lat:.6f}::{lon:.6f}"
        if (hit := self._cache_get(cache_key)) is not None:
            return hit.value

        if self.provider == "stadia":
            result = await self._reverse_stadia(lat, lon)
        else:
            result = await self._reverse_nominatim(lat, lon)

        self._cache_put(cache_key, result)
        return result

    async def batch_geocode(
        self, queries: list[str], country: str = "de"
    ) -> list[GeocodeResult | None]:
        """Sequenziell mit Rate-Limit. Für Nominatim Pflicht (kein Parallelismus!)."""
        results: list[GeocodeResult | None] = []
        for q in queries:
            results.append(await self.geocode(q, country=country))
        return results

    # ------------------------------------------------------------------
    # Nominatim-Impl
    # ------------------------------------------------------------------
    async def _geocode_nominatim(self, query: str, country: str) -> GeocodeResult | None:
        params: dict[str, str] = {
            "q": query,
            "format": "jsonv2",
            "limit": "1",
            "addressdetails": "1",
        }
        if country:
            params["countrycodes"] = country
        data = await self._rate_limited_get(
            f"{NOMINATIM_BASE_URL}/search",
            params=params,
            headers={"User-Agent": self.user_agent, "Accept-Language": "de,en"},
        )
        if not isinstance(data, list) or not data:
            return None
        return self._parse_nominatim_item(data[0])

    async def _reverse_nominatim(self, lat: float, lon: float) -> GeocodeResult | None:
        params = {
            "lat": f"{lat}",
            "lon": f"{lon}",
            "format": "jsonv2",
            "addressdetails": "1",
        }
        data = await self._rate_limited_get(
            f"{NOMINATIM_BASE_URL}/reverse",
            params=params,
            headers={"User-Agent": self.user_agent, "Accept-Language": "de,en"},
        )
        if not isinstance(data, dict) or "lat" not in data:
            return None
        return self._parse_nominatim_item(data)

    @staticmethod
    def _parse_nominatim_item(item: dict[str, Any]) -> GeocodeResult:
        address = item.get("address", {}) or {}
        importance = float(item.get("importance", 0.5) or 0.5)
        return GeocodeResult(
            lat=float(item["lat"]),
            lon=float(item["lon"]),
            display_name=str(item.get("display_name", "")),
            country=address.get("country"),
            city=(
                address.get("city")
                or address.get("town")
                or address.get("village")
                or address.get("municipality")
            ),
            postcode=address.get("postcode"),
            confidence=max(0.0, min(1.0, importance)),
        )

    # ------------------------------------------------------------------
    # Stadia-Impl (Pelias-kompatibel)
    # ------------------------------------------------------------------
    async def _geocode_stadia(self, query: str, country: str) -> GeocodeResult | None:
        if not self.stadia_api_key:
            raise GeocodingError("Stadia-Provider ausgewählt, aber kein API-Key gesetzt")
        params = {
            "text": query,
            "api_key": self.stadia_api_key,
            "size": "1",
        }
        if country:
            params["boundary.country"] = country.upper()
        data = await self._rate_limited_get(
            f"{STADIA_GEOCODER_BASE_URL}/search",
            params=params,
            headers={"User-Agent": self.user_agent},
        )
        return self._parse_stadia(data)

    async def _reverse_stadia(self, lat: float, lon: float) -> GeocodeResult | None:
        if not self.stadia_api_key:
            raise GeocodingError("Stadia-Provider ausgewählt, aber kein API-Key gesetzt")
        params = {
            "point.lat": f"{lat}",
            "point.lon": f"{lon}",
            "api_key": self.stadia_api_key,
            "size": "1",
        }
        data = await self._rate_limited_get(
            f"{STADIA_GEOCODER_BASE_URL}/reverse",
            params=params,
            headers={"User-Agent": self.user_agent},
        )
        return self._parse_stadia(data)

    @staticmethod
    def _parse_stadia(data: Any) -> GeocodeResult | None:
        features = (data or {}).get("features", []) if isinstance(data, dict) else []
        if not features:
            return None
        feat = features[0]
        props = feat.get("properties", {}) or {}
        coords = (feat.get("geometry") or {}).get("coordinates") or [0.0, 0.0]
        lon, lat = float(coords[0]), float(coords[1])
        return GeocodeResult(
            lat=lat,
            lon=lon,
            display_name=str(props.get("label", "")),
            country=props.get("country"),
            city=props.get("locality") or props.get("region"),
            postcode=props.get("postalcode"),
            confidence=float(props.get("confidence", 0.5) or 0.5),
        )

    # ------------------------------------------------------------------
    # HTTP + Rate-Limit + Cache
    # ------------------------------------------------------------------
    async def _rate_limited_get(
        self, url: str, *, params: dict[str, str], headers: dict[str, str]
    ) -> Any:
        async with self._semaphore:
            await self._respect_rate_limit()
            try:
                async with httpx.AsyncClient(timeout=self.timeout_s) as client:
                    resp = await client.get(url, params=params, headers=headers)
                    resp.raise_for_status()
            except httpx.HTTPError as exc:
                raise GeocodingError(f"Geocoding-Request fehlgeschlagen: {exc}") from exc
            self._last_request_ts = time.monotonic()
            return resp.json()

    async def _respect_rate_limit(self) -> None:
        if self.rate_limit_per_sec <= 0:
            return
        min_interval = 1.0 / self.rate_limit_per_sec
        elapsed = time.monotonic() - self._last_request_ts
        wait = min_interval - elapsed
        if wait > 0:
            await asyncio.sleep(wait)

    def _cache_get(self, key: str) -> _CacheEntry | None:
        entry = self._cache.get(key)
        if entry is None:
            return None
        if entry.expires_at < time.monotonic():
            self._cache.pop(key, None)
            return None
        return entry

    def _cache_put(self, key: str, value: GeocodeResult | None) -> None:
        self._cache[key] = _CacheEntry(
            value=value,
            expires_at=time.monotonic() + CACHE_TTL_SECONDS,
        )
