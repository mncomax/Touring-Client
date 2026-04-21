"""Tests für Pydantic-Schemas im Routing-Service."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.services.routing.schemas import (
    Coordinate,
    MatrixRequest,
    RouteRequest,
)


class TestCoordinate:
    def test_valid(self) -> None:
        c = Coordinate(lat=52.52, lon=13.405)
        assert c.lat == 52.52
        assert c.lon == 13.405

    def test_to_osrm_format(self) -> None:
        c = Coordinate(lat=52.52, lon=13.405)
        # OSRM erwartet lon,lat — nicht lat,lon!
        assert c.to_osrm() == "13.405,52.52"

    def test_lat_too_high_raises(self) -> None:
        with pytest.raises(ValidationError):
            Coordinate(lat=91.0, lon=0.0)

    def test_lat_too_low_raises(self) -> None:
        with pytest.raises(ValidationError):
            Coordinate(lat=-90.1, lon=0.0)

    def test_lon_too_high_raises(self) -> None:
        with pytest.raises(ValidationError):
            Coordinate(lat=0.0, lon=180.01)

    def test_lon_too_low_raises(self) -> None:
        with pytest.raises(ValidationError):
            Coordinate(lat=0.0, lon=-181.0)

    def test_boundaries_ok(self) -> None:
        Coordinate(lat=90.0, lon=180.0)
        Coordinate(lat=-90.0, lon=-180.0)


class TestRouteRequest:
    def test_needs_at_least_two_coords(self) -> None:
        with pytest.raises(ValidationError):
            RouteRequest(coordinates=[Coordinate(lat=52.52, lon=13.405)])

    def test_valid(self) -> None:
        req = RouteRequest(
            coordinates=[
                Coordinate(lat=52.52, lon=13.405),
                Coordinate(lat=50.94, lon=6.96),
            ]
        )
        assert len(req.coordinates) == 2
        assert req.profile == "driving"
        assert req.alternatives is False


class TestMatrixRequest:
    def test_requires_sources_and_destinations(self) -> None:
        with pytest.raises(ValidationError):
            MatrixRequest(sources=[], destinations=[Coordinate(lat=0.0, lon=0.0)])
        with pytest.raises(ValidationError):
            MatrixRequest(sources=[Coordinate(lat=0.0, lon=0.0)], destinations=[])

    def test_valid(self) -> None:
        req = MatrixRequest(
            sources=[Coordinate(lat=52.52, lon=13.405)],
            destinations=[
                Coordinate(lat=50.94, lon=6.96),
                Coordinate(lat=48.14, lon=11.58),
            ],
        )
        assert len(req.sources) == 1
        assert len(req.destinations) == 2
