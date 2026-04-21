"""WeatherService — Open-Meteo-Integration für Forecast und historische Klimawerte.

Routing-Logik:
  - Datum ≤ heute+14 Tage → echter Forecast via Open-Meteo /forecast
  - Datum > heute+14 Tage → historischer Durchschnitt (letzten 3 Jahre) via /archive

Open-Meteo ist kostenfrei, kein API-Key erforderlich.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from statistics import mean
from typing import Any, Literal

import httpx

from app.schemas.weather import WeatherData

logger = logging.getLogger(__name__)

# WMO Weather Interpretation Codes → Deutsche Beschreibung
# https://open-meteo.com/en/docs#weathervariables
_WMO_DESCRIPTIONS: dict[int, str] = {
    0: "Klar",
    1: "Überwiegend klar",
    2: "Teilweise bewölkt",
    3: "Bedeckt",
    45: "Nebel",
    48: "Gefrierender Nebel",
    51: "Leichter Nieselregen",
    53: "Nieselregen",
    55: "Starker Nieselregen",
    61: "Leichter Regen",
    63: "Regen",
    65: "Starker Regen",
    66: "Gefrierender Regen",
    67: "Starker gefrierender Regen",
    71: "Leichter Schneefall",
    73: "Schneefall",
    75: "Starker Schneefall",
    77: "Schneekörner",
    80: "Leichte Schauer",
    81: "Schauer",
    82: "Starke Schauer",
    85: "Leichte Schneeschauer",
    86: "Starke Schneeschauer",
    95: "Gewitter",
    96: "Gewitter mit Hagel",
    99: "Gewitter mit schwerem Hagel",
}

_DAILY_FIELDS = (
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "windspeed_10m_max",
    "weathercode",
)

RiskLevel = Literal["low", "medium", "high"]


def _wmo_description(code: int | None) -> str | None:
    if code is None:
        return None
    return _WMO_DESCRIPTIONS.get(code, f"WMO-Code {code}")


def _risk_level(code: int | None, wind_kmh: float | None) -> RiskLevel:
    """Leitet Risiko-Level aus WMO-Code und Windgeschwindigkeit ab.

    Hoch:   Gewitter (95, 96, 99), Schneesturm (Code 75 + Wind >60 km/h)
    Mittel: Starkregen (65, 67, 82), Wind >60 km/h, Gefrierender Regen
    Niedrig: alles andere
    """
    if code is not None:
        if code in {95, 96, 99}:
            return "high"
        if code == 75 and wind_kmh is not None and wind_kmh > 60:
            return "high"
        if code in {65, 67, 82, 86}:
            return "medium"
        if code in {63, 66, 81, 85}:
            return "medium"
    if wind_kmh is not None and wind_kmh > 80:
        return "high"
    if wind_kmh is not None and wind_kmh > 60:
        return "medium"
    return "low"


class WeatherService:
    """Holt Wetterdaten von Open-Meteo (kein API-Key benötigt)."""

    FORECAST_HORIZON_DAYS = 14

    def __init__(self, base_url: str = "https://api.open-meteo.com/v1") -> None:
        self._base_url = base_url.rstrip("/")

    async def get_weather(self, lat: float, lon: float, target_date: date) -> WeatherData:
        """Haupteinsprungpunkt: wählt automatisch Forecast oder Historisch."""
        cutoff = date.today() + timedelta(days=self.FORECAST_HORIZON_DAYS)
        if target_date > cutoff:
            return await self._get_historical_average(lat, lon, target_date)
        return await self._get_forecast(lat, lon, target_date)

    # ------------------------------------------------------------------
    # Forecast (≤ 14 Tage ab heute)
    # ------------------------------------------------------------------

    async def _get_forecast(self, lat: float, lon: float, target_date: date) -> WeatherData:
        params = {
            "latitude": str(lat),
            "longitude": str(lon),
            "daily": ",".join(_DAILY_FIELDS),
            "timezone": "Europe/Berlin",
            "start_date": target_date.isoformat(),
            "end_date": target_date.isoformat(),
        }
        data = await self._fetch("/forecast", params)
        return self._parse_daily(data, target_date, is_historical=False)

    # ------------------------------------------------------------------
    # Historischer Durchschnitt (> 14 Tage in der Zukunft)
    # ------------------------------------------------------------------

    async def _get_historical_average(
        self, lat: float, lon: float, target_date: date
    ) -> WeatherData:
        """Mittelt die Wetterdaten des gleichen Kalender-Tags der letzten 3 Jahre.

        Nutzt ein ±3-Tage-Fenster für numerische Stabilität — WMO empfiehlt
        mindestens ein 30-jähriges Klimanormal, aber 3 Jahre sind für V1 ausreichend.
        """
        results: list[WeatherData] = []
        for years_back in range(1, 4):
            hist_date = target_date.replace(year=target_date.year - years_back)
            window_start = hist_date - timedelta(days=3)
            window_end = hist_date + timedelta(days=3)
            params = {
                "latitude": str(lat),
                "longitude": str(lon),
                "daily": ",".join(_DAILY_FIELDS),
                "timezone": "Europe/Berlin",
                "start_date": window_start.isoformat(),
                "end_date": window_end.isoformat(),
            }
            try:
                data = await self._fetch("/archive", params)
                wd = self._parse_daily(data, hist_date, is_historical=True)
                results.append(wd)
            except Exception as exc:
                logger.warning(
                    "Historical weather fetch failed for %s (-%d years): %s",
                    target_date,
                    years_back,
                    exc,
                )

        if not results:
            return WeatherData(
                date=target_date,
                temp_max_c=None,
                temp_min_c=None,
                precipitation_mm=None,
                wind_speed_kmh=None,
                weather_code=None,
                weather_description=None,
                is_historical=True,
                risk_level="low",
            )

        return self._average_weather(results, target_date)

    # ------------------------------------------------------------------
    # HTTP-Client
    # ------------------------------------------------------------------

    async def _fetch(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
        data: dict[str, Any] = resp.json()
        if data.get("error"):
            raise ValueError(f"Open-Meteo Fehler: {data.get('reason', 'unbekannt')}")
        return data

    # ------------------------------------------------------------------
    # Parser + Aggregation
    # ------------------------------------------------------------------

    def _parse_daily(
        self,
        data: dict[str, Any],
        target_date: date,
        *,
        is_historical: bool,
    ) -> WeatherData:
        """Parst die Open-Meteo-daily-Response und sucht den Eintrag für target_date.

        Wenn kein exakter Treffer gefunden wird (z.B. historische API liefert Fenster),
        wird der mittlere Index des Fensters als Fallback verwendet.
        """
        daily: dict[str, Any] = data.get("daily", {})
        dates: list[str] = daily.get("time", [])
        target_str = target_date.isoformat()

        exact_idx = next((i for i, d in enumerate(dates) if d == target_str), None)
        # Fallback: mittlerer Index des gelieferten Fensters
        idx = exact_idx if exact_idx is not None else (len(dates) // 2 if dates else None)

        def _val(key: str) -> float | None:
            values: list[Any] = daily.get(key, [])
            if idx is None or idx >= len(values):
                return None
            v = values[idx]
            return float(v) if v is not None else None

        raw_codes: list[Any] = daily.get("weathercode", [])
        code: int | None = (
            int(raw_codes[idx])
            if (idx is not None and idx < len(raw_codes) and raw_codes[idx] is not None)
            else None
        )
        wind = _val("windspeed_10m_max")

        return WeatherData(
            date=target_date,
            temp_max_c=_val("temperature_2m_max"),
            temp_min_c=_val("temperature_2m_min"),
            precipitation_mm=_val("precipitation_sum"),
            wind_speed_kmh=wind,
            weather_code=code,
            weather_description=_wmo_description(code),
            is_historical=is_historical,
            risk_level=_risk_level(code, wind),
        )

    @staticmethod
    def _average_weather(items: list[WeatherData], target_date: date) -> WeatherData:
        """Mittelt Wetterdaten aus mehreren historischen Messungen (Klimamittelwert)."""

        def _avg(values: list[float | None]) -> float | None:
            clean = [v for v in values if v is not None]
            return round(mean(clean), 1) if clean else None

        # Häufigstes WMO-Code als dominanten Wert wählen
        codes = [w.weather_code for w in items if w.weather_code is not None]
        dominant_code: int | None = max(set(codes), key=codes.count) if codes else None

        avg_wind = _avg([w.wind_speed_kmh for w in items])

        return WeatherData(
            date=target_date,
            temp_max_c=_avg([w.temp_max_c for w in items]),
            temp_min_c=_avg([w.temp_min_c for w in items]),
            precipitation_mm=_avg([w.precipitation_mm for w in items]),
            wind_speed_kmh=avg_wind,
            weather_code=dominant_code,
            weather_description=_wmo_description(dominant_code),
            is_historical=True,
            risk_level=_risk_level(dominant_code, avg_wind),
        )
