"""OSRM-basierter Routing-Client mit optionalem Cloud-Fallback (Stadia Maps)."""
from __future__ import annotations

import logging
from typing import Any, Literal

import httpx

from .exceptions import (
    NoRouteFoundError,
    RoutingBackendUnavailableError,
    RoutingError,
)
from .schemas import (
    Coordinate,
    MatrixRequest,
    MatrixResponse,
    RouteRequest,
    RouteResponse,
    RouteStep,
)

logger = logging.getLogger(__name__)

Backend = Literal["self_hosted", "cloud"]

DEFAULT_TIMEOUT_S = 30.0


class RoutingClient:
    """Async-Client, der OSRM primär self-hosted nutzt und bei Fehlern auf einen
    Cloud-kompatiblen OSRM-Endpoint (z.B. Stadia Maps) zurückfällt.

    Fallback-Trigger:
      - ConnectError / ReadTimeout / RemoteProtocolError
      - HTTP 5xx von Self-Hosted
    """

    def __init__(
        self,
        self_hosted_url: str,
        cloud_fallback_url: str = "",
        cloud_api_key: str | None = None,
        timeout_s: float = DEFAULT_TIMEOUT_S,
    ) -> None:
        self.self_hosted_url = self_hosted_url.rstrip("/")
        self.cloud_fallback_url = cloud_fallback_url.rstrip("/")
        self.cloud_api_key = cloud_api_key
        self.timeout_s = timeout_s

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    async def health(self) -> bool:
        """Prüft Self-Hosted-Backend via /nearest mit Berlin-Koordinate.

        Der offizielle osrm-routed hat keinen /health-Endpoint, deshalb nutzen wir
        /nearest als De-facto-Smoke-Test.
        """
        berlin = Coordinate(lat=52.520008, lon=13.404954)
        try:
            async with self._client() as client:
                resp = await client.get(
                    f"{self.self_hosted_url}/nearest/v1/driving/{berlin.to_osrm()}"
                )
                resp.raise_for_status()
                return resp.json().get("code") == "Ok"
        except Exception as exc:
            logger.warning("OSRM self-hosted health check failed: %s", exc)
            return False

    async def route(self, req: RouteRequest) -> RouteResponse:
        coords_str = ";".join(c.to_osrm() for c in req.coordinates)
        path = f"/route/v1/{req.profile}/{coords_str}"
        params = {
            "overview": "full",
            "geometries": "polyline",
            "alternatives": "true" if req.alternatives else "false",
            "steps": "false",
        }
        data, backend = await self._request_with_fallback(path, params)
        logger.info("route served by backend=%s", backend)
        return self._parse_route(data)

    async def matrix(self, req: MatrixRequest) -> MatrixResponse:
        # OSRM /table nimmt eine kombinierte Coord-Liste + sources/destinations-Indizes
        all_coords: list[Coordinate] = [*req.sources, *req.destinations]
        coords_str = ";".join(c.to_osrm() for c in all_coords)
        n_src = len(req.sources)
        n_dst = len(req.destinations)
        sources_idx = ";".join(str(i) for i in range(n_src))
        destinations_idx = ";".join(str(i) for i in range(n_src, n_src + n_dst))

        path = f"/table/v1/{req.profile}/{coords_str}"
        params = {
            "sources": sources_idx,
            "destinations": destinations_idx,
            "annotations": "duration,distance",
        }
        data, backend = await self._request_with_fallback(path, params)
        logger.info("matrix served by backend=%s", backend)
        return self._parse_matrix(data)

    async def nearest(self, coord: Coordinate) -> Coordinate:
        path = f"/nearest/v1/driving/{coord.to_osrm()}"
        params = {"number": "1"}
        data, backend = await self._request_with_fallback(path, params)
        logger.info("nearest served by backend=%s", backend)
        waypoints = data.get("waypoints") or []
        if not waypoints:
            raise NoRouteFoundError("nearest: keine Waypoints im Response")
        lon, lat = waypoints[0]["location"]
        return Coordinate(lat=lat, lon=lon)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------
    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=self.timeout_s)

    async def _request_with_fallback(
        self, path: str, params: dict[str, str]
    ) -> tuple[dict[str, Any], Backend]:
        """Versucht zuerst Self-Hosted, dann Cloud. Gibt (data, backend) zurück."""
        self_hosted_error: str | None = None

        # 1) Self-hosted
        try:
            data = await self._do_request(self.self_hosted_url, path, params, with_key=False)
            return data, "self_hosted"
        except (httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError) as exc:
            self_hosted_error = f"{type(exc).__name__}: {exc}"
            logger.warning("self-hosted OSRM unreachable (%s), trying cloud fallback", exc)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code >= 500:
                self_hosted_error = f"HTTP {exc.response.status_code}"
                logger.warning("self-hosted OSRM 5xx (%s), trying cloud fallback", exc)
            else:
                # 4xx → kein Fallback, das ist ein Client-Error
                raise self._translate_http_error(exc) from exc
        except NoRouteFoundError:
            raise
        except Exception as exc:
            self_hosted_error = f"{type(exc).__name__}: {exc}"
            logger.warning("self-hosted OSRM failed (%s), trying cloud fallback", exc)

        # 2) Cloud-Fallback
        if not self.cloud_fallback_url:
            raise RoutingBackendUnavailableError(self_hosted_error or "unknown")

        cloud_params = dict(params)
        if self.cloud_api_key:
            cloud_params["api_key"] = self.cloud_api_key
        try:
            data = await self._do_request(
                self.cloud_fallback_url, path, cloud_params, with_key=True
            )
            return data, "cloud"
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code < 500:
                raise self._translate_http_error(exc) from exc
            raise RoutingBackendUnavailableError(
                self_hosted_error or "unknown",
                f"HTTP {exc.response.status_code}",
            ) from exc
        except Exception as exc:
            raise RoutingBackendUnavailableError(
                self_hosted_error or "unknown",
                f"{type(exc).__name__}: {exc}",
            ) from exc

    async def _do_request(
        self, base_url: str, path: str, params: dict[str, str], with_key: bool
    ) -> dict[str, Any]:
        url = f"{base_url}{path}"
        async with self._client() as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
        data = resp.json()
        code = data.get("code", "Ok")
        if code != "Ok":
            # OSRM-spezifische Codes: NoRoute, NoSegment, InvalidInput, …
            message = data.get("message") or code
            if code in {"NoRoute", "NoSegment", "NoTrips", "NoMatch"}:
                raise NoRouteFoundError(f"{code}: {message}")
            raise RoutingError(f"OSRM error: {code} — {message}")
        return data

    @staticmethod
    def _translate_http_error(exc: httpx.HTTPStatusError) -> RoutingError:
        status = exc.response.status_code
        if status == 400:
            return RoutingError(f"Ungültige Routing-Anfrage (HTTP 400): {exc.response.text[:200]}")
        return RoutingError(f"OSRM HTTP {status}: {exc.response.text[:200]}")

    # ------------------------------------------------------------------
    # Parsers
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_route(data: dict[str, Any]) -> RouteResponse:
        routes = data.get("routes") or []
        if not routes:
            raise NoRouteFoundError("OSRM-Response enthält keine routes")
        primary = routes[0]
        steps_data: list[RouteStep] = []
        for leg in primary.get("legs", []):
            for step in leg.get("steps", []):
                steps_data.append(
                    RouteStep(
                        distance_m=float(step.get("distance", 0.0)),
                        duration_s=float(step.get("duration", 0.0)),
                        instruction=(step.get("maneuver") or {}).get("type"),
                    )
                )
        return RouteResponse(
            distance_m=float(primary["distance"]),
            duration_s=float(primary["duration"]),
            geometry=str(primary.get("geometry", "")),
            steps=steps_data,
        )

    @staticmethod
    def _parse_matrix(data: dict[str, Any]) -> MatrixResponse:
        durations = data.get("durations")
        distances = data.get("distances")
        if durations is None:
            raise RoutingError("Matrix-Response ohne 'durations'")
        # distances ist optional (erst bei annotations=distance), defaultet auf None-Matrix
        if distances is None:
            distances = [[0.0 for _ in row] for row in durations]
        # Null-Werte (= keine Route) als inf behandeln
        normalized_durations = [
            [float(v) if v is not None else float("inf") for v in row] for row in durations
        ]
        normalized_distances = [
            [float(v) if v is not None else float("inf") for v in row] for row in distances
        ]
        return MatrixResponse(
            durations_s=normalized_durations,
            distances_m=normalized_distances,
        )
