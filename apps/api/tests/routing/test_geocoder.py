"""Tests für den Geocoder (Nominatim + Stadia Mocks)."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import httpx
import pytest
import respx

from app.services.routing.geocoder import (
    NOMINATIM_BASE_URL,
    Geocoder,
)


def _nominatim_item() -> dict:
    return {
        "lat": "52.5109",
        "lon": "13.4417",
        "display_name": "Astra Kulturhaus, Revaler Str., Friedrichshain, Berlin",
        "importance": 0.75,
        "address": {
            "country": "Deutschland",
            "city": "Berlin",
            "postcode": "10245",
        },
    }


@pytest.mark.asyncio
class TestGeocodeNominatim:
    @respx.mock
    async def test_geocode_happy_path(self) -> None:
        route = respx.get(f"{NOMINATIM_BASE_URL}/search").mock(
            return_value=httpx.Response(200, json=[_nominatim_item()])
        )
        geocoder = Geocoder(rate_limit_per_sec=0)
        result = await geocoder.geocode("Astra Kulturhaus, Berlin")

        assert route.called
        assert result is not None
        assert result.lat == pytest.approx(52.5109)
        assert result.lon == pytest.approx(13.4417)
        assert result.city == "Berlin"
        assert result.country == "Deutschland"
        assert result.postcode == "10245"
        assert 0.0 <= result.confidence <= 1.0

    @respx.mock
    async def test_geocode_zero_results_returns_none(self) -> None:
        respx.get(f"{NOMINATIM_BASE_URL}/search").mock(
            return_value=httpx.Response(200, json=[])
        )
        geocoder = Geocoder(rate_limit_per_sec=0)
        result = await geocoder.geocode("ThisPlaceDoesNotExistOnEarth12345")
        assert result is None

    @respx.mock
    async def test_geocode_sets_user_agent(self) -> None:
        route = respx.get(f"{NOMINATIM_BASE_URL}/search").mock(
            return_value=httpx.Response(200, json=[_nominatim_item()])
        )
        geocoder = Geocoder(rate_limit_per_sec=0, user_agent="TestAgent/1.0")
        await geocoder.geocode("Berlin")

        req = route.calls.last.request
        assert req.headers.get("user-agent") == "TestAgent/1.0"

    @respx.mock
    async def test_geocode_cache_hit_does_not_recall_api(self) -> None:
        route = respx.get(f"{NOMINATIM_BASE_URL}/search").mock(
            return_value=httpx.Response(200, json=[_nominatim_item()])
        )
        geocoder = Geocoder(rate_limit_per_sec=0)
        r1 = await geocoder.geocode("Astra Kulturhaus, Berlin")
        r2 = await geocoder.geocode("Astra Kulturhaus, Berlin")
        assert r1 == r2
        assert route.call_count == 1

    @respx.mock
    async def test_reverse_happy_path(self) -> None:
        respx.get(f"{NOMINATIM_BASE_URL}/reverse").mock(
            return_value=httpx.Response(200, json=_nominatim_item())
        )
        geocoder = Geocoder(rate_limit_per_sec=0)
        result = await geocoder.reverse(52.5109, 13.4417)
        assert result is not None
        assert result.city == "Berlin"


@pytest.mark.asyncio
class TestRateLimit:
    @respx.mock
    async def test_rate_limit_triggers_sleep(self) -> None:
        respx.get(f"{NOMINATIM_BASE_URL}/search").mock(
            return_value=httpx.Response(200, json=[_nominatim_item()])
        )
        geocoder = Geocoder(rate_limit_per_sec=1.0)

        with patch(
            "app.services.routing.geocoder.asyncio.sleep",
            new=AsyncMock(),
        ) as mock_sleep:
            await geocoder.batch_geocode(
                ["Astra Berlin", "Kantine am Berghain", "Watergate Berlin"]
            )
            # Nach dem ersten Request sollte asyncio.sleep für die folgenden aufgerufen werden.
            # Mindestens einmal muss sleep mit positiver Dauer aufgerufen worden sein.
            sleep_calls = [c for c in mock_sleep.await_args_list if c.args and c.args[0] > 0]
            assert len(sleep_calls) >= 1


@pytest.mark.asyncio
class TestBatch:
    @respx.mock
    async def test_batch_geocode_mix_of_results_and_none(self) -> None:
        respx.get(f"{NOMINATIM_BASE_URL}/search").mock(
            side_effect=[
                httpx.Response(200, json=[_nominatim_item()]),
                httpx.Response(200, json=[]),
                httpx.Response(200, json=[_nominatim_item()]),
            ]
        )
        geocoder = Geocoder(rate_limit_per_sec=0)
        results = await geocoder.batch_geocode(["a", "b", "c"])
        assert len(results) == 3
        assert results[0] is not None
        assert results[1] is None
        assert results[2] is not None
