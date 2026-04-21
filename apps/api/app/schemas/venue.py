"""Venue-Schemas."""
from __future__ import annotations

from datetime import datetime, time
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import EmailStr, Field

from app.schemas.common import BaseSchema, CountryCode, Pagination


class CapacityType(StrEnum):
    STANDING = "standing"
    SEATED = "seated"
    MIXED = "mixed"


class ParkingSize(StrEnum):
    SMALL_VAN = "small_van"
    SPRINTER = "sprinter"
    NIGHTLINER = "nightliner"


class VenueContact(BaseSchema):
    name: str
    role: str | None = None
    email: EmailStr | None = None
    phone: str | None = None


class VenueBase(BaseSchema):
    name: str | None = Field(default=None, max_length=200)
    address: str | None = None
    city: str | None = None
    country: CountryCode | None = None
    postal_code: str | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    capacity: int | None = Field(default=None, ge=0)
    capacity_type: CapacityType | None = None
    rent_amount: float | None = Field(default=None, ge=0)
    rent_currency: str = "EUR"
    door_deal_artist_percentage: float | None = Field(default=None, ge=0, le=100)
    door_deal_promoter_percentage: float | None = Field(default=None, ge=0, le=100)
    gema_included: bool = False
    curfew: time | None = None
    load_in_time: time | None = None
    stage_size: str | None = None
    has_backline: bool = False
    parking_spots: int | None = Field(default=None, ge=0)
    parking_size: ParkingSize | None = None
    radius_clause_km: int | None = Field(default=None, ge=0)
    radius_clause_days_before: int | None = Field(default=None, ge=0)
    radius_clause_days_after: int | None = Field(default=None, ge=0)
    contacts: list[VenueContact] = Field(default_factory=list)
    rating: int | None = Field(default=None, ge=1, le=10)
    notes: str | None = None


class VenueCreate(VenueBase):
    name: str = Field(..., max_length=200)
    address: str
    city: str
    country: CountryCode


class VenueUpdate(VenueBase):
    """Partial-Update — alle Felder optional."""


class VenueRead(VenueBase):
    id: UUID
    user_id: UUID
    name: str
    address: str
    city: str
    country: CountryCode
    created_at: datetime
    updated_at: datetime


Venue = VenueRead


class VenuePage(BaseSchema):
    items: list[VenueRead]
    pagination: Pagination


class VenueImportRow(BaseSchema):
    name: str
    address: str
    city: str
    country: CountryCode
    postal_code: str | None = None
    capacity: int | None = None
    rent_amount: float | None = None
    radius_clause_km: int | None = None
    notes: str | None = None


class VenueImportError(BaseSchema):
    row_number: int
    reason: str
    data: dict[str, Any] | None = None


class VenueImportResult(BaseSchema):
    total_rows: int
    imported: int
    failed: int
    errors: list[VenueImportError] = Field(default_factory=list)
    dry_run: bool = False
