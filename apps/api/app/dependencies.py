"""FastAPI Dependency-Provider: Supabase-Client, Geocoder."""
from __future__ import annotations

from supabase import Client, create_client

from app.config import get_settings
from app.services.routing.geocoder import Geocoder


def get_supabase_client() -> Client:
    """Per-Request Supabase-Client (service-role; User-Isolation via explizite user_id-Filter)."""
    settings = get_settings()
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


def get_geocoder() -> Geocoder:
    """Geocoder-Instanz mit optionalem Stadia-API-Key."""
    settings = get_settings()
    return Geocoder(stadia_api_key=settings.stadia_api_key or None)
