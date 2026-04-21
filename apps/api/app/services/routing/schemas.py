"""Pydantic V2 Schemas für den Routing-Service."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Coordinate(BaseModel):
    """Geografische Koordinate (WGS84)."""

    model_config = ConfigDict(frozen=True)

    lat: float = Field(..., description="Breitengrad in Grad (-90..90)")
    lon: float = Field(..., description="Längengrad in Grad (-180..180)")

    @field_validator("lat")
    @classmethod
    def _validate_lat(cls, v: float) -> float:
        if not -90.0 <= v <= 90.0:
            raise ValueError(f"lat muss im Bereich [-90, 90] liegen, bekam {v}")
        return v

    @field_validator("lon")
    @classmethod
    def _validate_lon(cls, v: float) -> float:
        if not -180.0 <= v <= 180.0:
            raise ValueError(f"lon muss im Bereich [-180, 180] liegen, bekam {v}")
        return v

    def to_osrm(self) -> str:
        """OSRM erwartet Format `{lon},{lat}` (nicht lat,lon!)."""
        return f"{self.lon},{self.lat}"


RoutingProfile = Literal["driving"]


class RouteRequest(BaseModel):
    coordinates: list[Coordinate] = Field(..., min_length=2)
    profile: RoutingProfile = "driving"
    alternatives: bool = False

    @model_validator(mode="after")
    def _check_min_two(self) -> RouteRequest:
        if len(self.coordinates) < 2:
            raise ValueError("RouteRequest benötigt mindestens 2 Koordinaten")
        return self


class RouteStep(BaseModel):
    distance_m: float = Field(..., ge=0)
    duration_s: float = Field(..., ge=0)
    instruction: str | None = None


class RouteResponse(BaseModel):
    distance_m: float = Field(..., ge=0)
    duration_s: float = Field(..., ge=0)
    geometry: str = Field(..., description="Polyline-encoded geometry (precision=5)")
    steps: list[RouteStep] = Field(default_factory=list)


class MatrixRequest(BaseModel):
    sources: list[Coordinate] = Field(..., min_length=1)
    destinations: list[Coordinate] = Field(..., min_length=1)
    profile: RoutingProfile = "driving"


class MatrixResponse(BaseModel):
    durations_s: list[list[float]]
    distances_m: list[list[float]]


class GeocodeResult(BaseModel):
    """Normalisiertes Geocoding-Ergebnis (Provider-unabhängig)."""

    lat: float
    lon: float
    display_name: str
    country: str | None = None
    city: str | None = None
    postcode: str | None = None
    confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Confidence-Score 0..1; Nominatim liefert keinen → heuristisch gesetzt",
    )

    @field_validator("lat")
    @classmethod
    def _validate_lat(cls, v: float) -> float:
        if not -90.0 <= v <= 90.0:
            raise ValueError(f"lat muss im Bereich [-90, 90] liegen, bekam {v}")
        return v

    @field_validator("lon")
    @classmethod
    def _validate_lon(cls, v: float) -> float:
        if not -180.0 <= v <= 180.0:
            raise ValueError(f"lon muss im Bereich [-180, 180] liegen, bekam {v}")
        return v
