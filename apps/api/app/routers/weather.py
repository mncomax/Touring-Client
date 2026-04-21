"""Weather-Router — Wetterdaten für Shows via Open-Meteo.

Endpoints:
  GET  /shows/{show_id}/weather  → WeatherData (holt Show + Venue aus DB)
  POST /weather/batch            → list[WeatherData] (Koordinaten im Request-Body)
"""
from __future__ import annotations

import asyncio
import logging
from datetime import date as date_type
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from supabase import Client

from app.auth.dependencies import get_current_user
from app.auth.schemas import UserContext
from app.dependencies import get_supabase_client
from app.schemas.weather import BatchWeatherRequest, BatchWeatherResponse, WeatherData
from app.services.weather_service import WeatherService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["weather"])


def _get_weather_service() -> WeatherService:
    return WeatherService()


_WsDep = Annotated[WeatherService, Depends(_get_weather_service)]
_UserDep = Annotated[UserContext, Depends(get_current_user)]
_DbDep = Annotated[Client, Depends(get_supabase_client)]


@router.get(
    "/shows/{show_id}/weather",
    response_model=WeatherData,
    summary="Wetterdaten für eine Show abrufen",
    description=(
        "Holt Show-Datum und Venue-Koordinaten aus der DB und liefert Wetterdaten. "
        "Datum ≤ heute+14 Tage → Forecast; sonst Klimamittelwert (Ø letzten 3 Jahre)."
    ),
)
async def get_show_weather(
    show_id: UUID,
    svc: _WsDep,
    user: _UserDep,
    db: _DbDep,
) -> WeatherData:
    show_resp = await (
        db.table("shows")
        .select("id, date, venue_id, tours!inner(user_id)")
        .eq("id", str(show_id))
        .eq("tours.user_id", str(user.user_id))
        .single()
        .execute()
    )
    if not show_resp.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Show {show_id} nicht gefunden.",
        )
    show = show_resp.data
    venue_id: str | None = show.get("venue_id")
    if not venue_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Show hat kein Venue — Koordinaten nicht verfügbar.",
        )

    venue_resp = await (
        db.table("venues")
        .select("lat, lng")
        .eq("id", venue_id)
        .eq("user_id", str(user.user_id))
        .single()
        .execute()
    )
    if not venue_resp.data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Venue nicht gefunden oder Koordinaten fehlen.",
        )
    venue = venue_resp.data
    lat: float | None = venue.get("lat")
    lng: float | None = venue.get("lng")
    if lat is None or lng is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Venue-Koordinaten unvollständig (lat/lng fehlt).",
        )

    show_date = date_type.fromisoformat(show["date"])
    return await svc.get_weather(lat, lng, show_date)


@router.post(
    "/weather/batch",
    response_model=list[BatchWeatherResponse],
    summary="Wetterdaten für mehrere Shows (Batch)",
    description=(
        "Batch-Abruf für Show-Timeline. Koordinaten und Datum werden direkt im "
        "Request-Body mitgeschickt — kein DB-Lookup erforderlich."
    ),
)
async def batch_weather(
    body: list[BatchWeatherRequest],
    svc: _WsDep,
    user: _UserDep,
) -> list[BatchWeatherResponse]:
    if not body:
        return []

    async def _fetch_one(req: BatchWeatherRequest) -> BatchWeatherResponse:
        try:
            weather = await svc.get_weather(req.lat, req.lon, req.date)
            return BatchWeatherResponse(show_id=req.show_id, weather=weather)
        except Exception as exc:
            logger.warning(
                "Batch weather fetch failed for show %s: %s", req.show_id, exc
            )
            return BatchWeatherResponse(show_id=req.show_id, weather=None, error=str(exc))

    results = await asyncio.gather(*[_fetch_one(r) for r in body])
    return list(results)
