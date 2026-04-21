"""Tests für RoutingClient (respx-Mocks für httpx)."""
from __future__ import annotations

import httpx
import pytest
import respx
from pydantic import ValidationError

from app.services.routing.client import RoutingClient
from app.services.routing.exceptions import (
    NoRouteFoundError,
    RoutingBackendUnavailableError,
)
from app.services.routing.schemas import (
    Coordinate,
    MatrixRequest,
    RouteRequest,
)

SELF_URL = "http://localhost:5000"
CLOUD_URL = "https://route.stadiamaps.com"

BERLIN = Coordinate(lat=52.520008, lon=13.404954)
KOELN = Coordinate(lat=50.937531, lon=6.960279)


def _ok_route_body() -> dict:
    return {
        "code": "Ok",
        "routes": [
            {
                "distance": 573000.0,
                "duration": 20400.0,
                "geometry": "_p~iF~ps|U_ulLnnqC",
                "legs": [
                    {
                        "steps": [
                            {
                                "distance": 1000.0,
                                "duration": 60.0,
                                "maneuver": {"type": "depart"},
                            },
                            {
                                "distance": 572000.0,
                                "duration": 20340.0,
                                "maneuver": {"type": "arrive"},
                            },
                        ]
                    }
                ],
            }
        ],
    }


def _ok_matrix_body() -> dict:
    return {
        "code": "Ok",
        "durations": [[0.0, 20400.0], [20400.0, 0.0]],
        "distances": [[0.0, 573000.0], [573000.0, 0.0]],
    }


@pytest.mark.asyncio
class TestRouteHappyPath:
    @respx.mock
    async def test_self_hosted_route_success(self) -> None:
        route = respx.get(
            f"{SELF_URL}/route/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(return_value=httpx.Response(200, json=_ok_route_body()))

        client = RoutingClient(
            self_hosted_url=SELF_URL,
            cloud_fallback_url=CLOUD_URL,
            cloud_api_key="dummy",
        )
        req = RouteRequest(coordinates=[BERLIN, KOELN])
        result = await client.route(req)

        assert route.called
        assert result.distance_m == pytest.approx(573000.0)
        assert result.duration_s == pytest.approx(20400.0)
        assert result.geometry == "_p~iF~ps|U_ulLnnqC"
        assert len(result.steps) == 2


@pytest.mark.asyncio
class TestFallback:
    @respx.mock
    async def test_self_hosted_503_falls_back_to_cloud(self) -> None:
        self_hosted = respx.get(
            f"{SELF_URL}/route/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(return_value=httpx.Response(503, text="backend down"))
        cloud = respx.get(
            f"{CLOUD_URL}/route/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(return_value=httpx.Response(200, json=_ok_route_body()))

        client = RoutingClient(
            self_hosted_url=SELF_URL,
            cloud_fallback_url=CLOUD_URL,
            cloud_api_key="test-key",
        )
        result = await client.route(RouteRequest(coordinates=[BERLIN, KOELN]))

        assert self_hosted.called
        assert cloud.called
        assert result.distance_m == pytest.approx(573000.0)
        # Cloud-Call muss API-Key mitgeschickt haben
        cloud_req = cloud.calls.last.request
        assert "api_key=test-key" in str(cloud_req.url)

    @respx.mock
    async def test_self_hosted_connect_error_falls_back_to_cloud(self) -> None:
        respx.get(
            f"{SELF_URL}/route/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(side_effect=httpx.ConnectError("connection refused"))
        cloud = respx.get(
            f"{CLOUD_URL}/route/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(return_value=httpx.Response(200, json=_ok_route_body()))

        client = RoutingClient(
            self_hosted_url=SELF_URL,
            cloud_fallback_url=CLOUD_URL,
            cloud_api_key="test-key",
        )
        result = await client.route(RouteRequest(coordinates=[BERLIN, KOELN]))
        assert cloud.called
        assert result.distance_m > 0

    @respx.mock
    async def test_both_backends_unavailable_raises(self) -> None:
        respx.get(
            f"{SELF_URL}/route/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(side_effect=httpx.ConnectError("connection refused"))
        respx.get(
            f"{CLOUD_URL}/route/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(side_effect=httpx.ConnectError("dns lookup failed"))

        client = RoutingClient(
            self_hosted_url=SELF_URL,
            cloud_fallback_url=CLOUD_URL,
            cloud_api_key="test-key",
        )
        with pytest.raises(RoutingBackendUnavailableError):
            await client.route(RouteRequest(coordinates=[BERLIN, KOELN]))

    @respx.mock
    async def test_self_hosted_down_no_cloud_configured_raises(self) -> None:
        respx.get(
            f"{SELF_URL}/route/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(side_effect=httpx.ConnectError("connection refused"))

        client = RoutingClient(self_hosted_url=SELF_URL, cloud_fallback_url="")
        with pytest.raises(RoutingBackendUnavailableError):
            await client.route(RouteRequest(coordinates=[BERLIN, KOELN]))


@pytest.mark.asyncio
class TestRouteErrors:
    async def test_empty_coords_raises_validation_error(self) -> None:
        with pytest.raises(ValidationError):
            RouteRequest(coordinates=[])

    @respx.mock
    async def test_osrm_no_route_raises(self) -> None:
        respx.get(
            f"{SELF_URL}/route/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(
            return_value=httpx.Response(
                200, json={"code": "NoRoute", "message": "Impossible route"}
            )
        )
        client = RoutingClient(self_hosted_url=SELF_URL)
        with pytest.raises(NoRouteFoundError):
            await client.route(RouteRequest(coordinates=[BERLIN, KOELN]))


@pytest.mark.asyncio
class TestMatrix:
    @respx.mock
    async def test_matrix_happy_path(self) -> None:
        # 1 source + 1 destination → kombinierte Coords "13.4,52.5;7.0,50.9"
        respx.get(
            f"{SELF_URL}/table/v1/driving/13.404954,52.520008;6.960279,50.937531"
        ).mock(return_value=httpx.Response(200, json=_ok_matrix_body()))

        client = RoutingClient(self_hosted_url=SELF_URL)
        req = MatrixRequest(sources=[BERLIN], destinations=[KOELN])
        result = await client.matrix(req)

        assert result.durations_s == [[0.0, 20400.0], [20400.0, 0.0]]
        assert result.distances_m == [[0.0, 573000.0], [573000.0, 0.0]]


@pytest.mark.asyncio
class TestNearest:
    @respx.mock
    async def test_nearest_returns_snapped_coord(self) -> None:
        respx.get(f"{SELF_URL}/nearest/v1/driving/13.404954,52.520008").mock(
            return_value=httpx.Response(
                200,
                json={
                    "code": "Ok",
                    "waypoints": [
                        {"location": [13.404900, 52.519900], "name": "Unter den Linden"}
                    ],
                },
            )
        )
        client = RoutingClient(self_hosted_url=SELF_URL)
        snapped = await client.nearest(BERLIN)
        assert snapped.lon == pytest.approx(13.4049)
        assert snapped.lat == pytest.approx(52.5199)


@pytest.mark.asyncio
class TestHealth:
    @respx.mock
    async def test_health_ok(self) -> None:
        respx.get(f"{SELF_URL}/nearest/v1/driving/13.404954,52.520008").mock(
            return_value=httpx.Response(
                200, json={"code": "Ok", "waypoints": [{"location": [13.4, 52.5]}]}
            )
        )
        client = RoutingClient(self_hosted_url=SELF_URL)
        assert await client.health() is True

    @respx.mock
    async def test_health_down_returns_false(self) -> None:
        respx.get(f"{SELF_URL}/nearest/v1/driving/13.404954,52.520008").mock(
            side_effect=httpx.ConnectError("no server")
        )
        client = RoutingClient(self_hosted_url=SELF_URL)
        assert await client.health() is False
