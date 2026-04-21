"""Routing-Schemas (OSRM-basiert)."""
from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from app.schemas.common import BaseSchema


class RoutingProfile(StrEnum):
    CAR = "car"
    VAN = "van"
    TRUCK = "truck"


class Coordinate(BaseSchema):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)


class RoutingMatrixRequest(BaseSchema):
    coordinates: list[Coordinate] = Field(..., min_length=2, max_length=100)
    profile: RoutingProfile = RoutingProfile.CAR


class RoutingMatrixResponse(BaseSchema):
    durations_seconds: list[list[float]]
    distances_meters: list[list[float]]


class RoutingRouteRequest(BaseSchema):
    from_: Coordinate = Field(..., alias="from")
    to: Coordinate
    profile: RoutingProfile = RoutingProfile.CAR
    include_geometry: bool = False


class RoutingRouteResponse(BaseSchema):
    duration_seconds: float
    distance_meters: float
    geometry: str | None = None
