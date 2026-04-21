"""Weather-Schemas — Wetter-Daten für Shows via Open-Meteo."""
from __future__ import annotations

from datetime import date
from typing import Literal

from app.schemas.common import BaseSchema


class WeatherData(BaseSchema):
    date: date
    temp_max_c: float | None
    temp_min_c: float | None
    precipitation_mm: float | None
    wind_speed_kmh: float | None
    weather_code: int | None  # WMO Weather Interpretation Code
    weather_description: str | None  # Deutsche Beschreibung
    is_historical: bool = False
    risk_level: Literal["low", "medium", "high"] = "low"


class BatchWeatherRequest(BaseSchema):
    show_id: str
    lat: float
    lon: float
    date: date


class BatchWeatherResponse(BaseSchema):
    show_id: str
    weather: WeatherData | None
    error: str | None = None
