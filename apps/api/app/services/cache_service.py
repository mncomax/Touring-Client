"""Redis-Cache-Service — async Wrapper für häufige Cache-Operationen.

Nutzt redis.asyncio (redis[asyncio] >= 5.2.0).
Wichtigste Anwendungsfälle:
  - OSRM-Distance-Matrix (TTL 24h)
  - Geocoding-Ergebnisse (TTL 1h)
  - LLM-Antworten (TTL konfigurierbar)

Cache-Keys sind deterministisch: sortierte ID-Listen → SHA256-Hash.
"""
from __future__ import annotations

import hashlib
import json
import logging

import redis.asyncio as aioredis

from app.services.routing.schemas import MatrixResponse

logger = logging.getLogger(__name__)

_MATRIX_CACHE_PREFIX = "matrix:"
_DEFAULT_TTL_S = 3600
_MATRIX_TTL_S = 86400  # 24h


class CacheService:
    def __init__(self, redis_url: str) -> None:
        self._redis: aioredis.Redis = aioredis.from_url(  # type: ignore[assignment]
            redis_url,
            encoding="utf-8",
            decode_responses=False,
        )

    # ------------------------------------------------------------------
    # Basis-Operationen
    # ------------------------------------------------------------------

    async def get(self, key: str) -> bytes | None:
        try:
            return await self._redis.get(key)  # type: ignore[return-value]
        except Exception as exc:
            logger.warning("Cache GET fehlgeschlagen key=%s: %s", key, exc)
            return None

    async def set(self, key: str, value: bytes, ttl_s: int = _DEFAULT_TTL_S) -> None:
        try:
            await self._redis.set(key, value, ex=ttl_s)
        except Exception as exc:
            logger.warning("Cache SET fehlgeschlagen key=%s: %s", key, exc)

    async def delete(self, key: str) -> None:
        try:
            await self._redis.delete(key)
        except Exception as exc:
            logger.warning("Cache DELETE fehlgeschlagen key=%s: %s", key, exc)

    async def close(self) -> None:
        await self._redis.aclose()

    # ------------------------------------------------------------------
    # Distance-Matrix (spezialisiert)
    # ------------------------------------------------------------------

    async def get_matrix_cache(
        self,
        source_ids: list[str],
        dest_ids: list[str],
    ) -> MatrixResponse | None:
        key = self._matrix_key(source_ids, dest_ids)
        raw = await self.get(key)
        if raw is None:
            return None
        try:
            data = json.loads(raw)
            return MatrixResponse.model_validate(data)
        except Exception as exc:
            logger.warning("Matrix-Cache-Deserialisierung fehlgeschlagen: %s", exc)
            return None

    async def set_matrix_cache(
        self,
        source_ids: list[str],
        dest_ids: list[str],
        result: MatrixResponse,
        ttl_s: int = _MATRIX_TTL_S,
    ) -> None:
        key = self._matrix_key(source_ids, dest_ids)
        raw = result.model_dump_json().encode("utf-8")
        await self.set(key, raw, ttl_s=ttl_s)

    # ------------------------------------------------------------------
    # Internes
    # ------------------------------------------------------------------

    @staticmethod
    def _matrix_key(source_ids: list[str], dest_ids: list[str]) -> str:
        """Deterministischer Cache-Key: sortierte IDs → SHA256."""
        combined = ":".join(sorted(source_ids)) + "|" + ":".join(sorted(dest_ids))
        digest = hashlib.sha256(combined.encode()).hexdigest()[:16]
        return f"{_MATRIX_CACHE_PREFIX}{digest}"
