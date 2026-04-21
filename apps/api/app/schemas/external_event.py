"""External-Event-Schemas (Festivals, Gastauftritte)."""
from __future__ import annotations

from datetime import date as date_type
from datetime import datetime
from enum import StrEnum
from typing import Literal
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


# ---------------------------------------------------------------------------
# Proximity- und Radius-Schemas (für evaluate-Endpoint)
# ---------------------------------------------------------------------------


class NearbyShow(BaseSchema):
    """Eine eigene Show in der Nähe des External Events."""

    show_id: UUID
    venue_name: str
    city: str
    date: date_type
    distance_km: float = Field(ge=0.0)


class RadiusConflict(BaseSchema):
    """Radius-Klausel-Verletzung: Distanz UND Zeitfenster sind gleichzeitig verletzt.

    conflict_type "both" bedeutet einen echten Vertragskonflikt (beide Bedingungen erfüllt).
    """

    venue_id: UUID
    venue_name: str
    clause_km: int = Field(ge=0)
    clause_days_before: int = Field(ge=0)
    clause_days_after: int = Field(ge=0)
    conflict_type: Literal["distance", "time", "both"]


class ExternalEventWithProximity(ExternalEventRead):
    """ExternalEventRead erweitert um Proximity-Analyse."""

    nearest_own_shows: list[NearbyShow] = Field(default_factory=list)
    radius_conflicts: list[RadiusConflict] = Field(default_factory=list)
    proximity_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="0 = kein naher Show, 1 = ideal (nah + zeitlich passend)",
    )
