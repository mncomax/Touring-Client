"""External-Event-Schemas (Festivals, Gastauftritte)."""
from __future__ import annotations

from datetime import date as date_type
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema, CountryCode, Pagination


class ExternalEventType(StrEnum):
    FESTIVAL = "festival"
    GUEST_APPEARANCE = "guest_appearance"
    PRIVATE_SHOW = "private_show"
    OTHER = "other"


class ExternalEventStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class ExternalEventBase(BaseSchema):
    name: str | None = None
    type: ExternalEventType | None = None
    date: date_type | None = None
    venue_id: UUID | None = None
    lat: float | None = None
    lng: float | None = None
    city: str | None = None
    country: CountryCode = CountryCode.DE
    gae: float | None = Field(default=None, ge=0)
    gae_currency: str = "EUR"
    rating: int | None = Field(default=None, ge=1, le=10)
    notes: str | None = None
    status: ExternalEventStatus = ExternalEventStatus.PENDING


class ExternalEventCreate(ExternalEventBase):
    name: str
    type: ExternalEventType
    date: date_type


class ExternalEventUpdate(ExternalEventBase):
    """Partial-Update — alle Felder optional."""


class ExternalEventRead(ExternalEventBase):
    id: UUID
    user_id: UUID
    name: str
    type: ExternalEventType
    date: date_type
    status: ExternalEventStatus
    created_at: datetime
    updated_at: datetime


ExternalEvent = ExternalEventRead


class ExternalEventPage(BaseSchema):
    items: list[ExternalEventRead]
    pagination: Pagination
