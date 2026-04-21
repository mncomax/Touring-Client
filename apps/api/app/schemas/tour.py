"""Tour-Schemas.

Entspricht 1:1 dem `Tour`-Objekt in `apps/api/openapi.yaml`.
"""
from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema, Pagination


class TourStatus(StrEnum):
    DRAFT = "draft"
    PLANNING = "planning"
    CONFIRMED = "confirmed"
    ONGOING = "ongoing"
    COMPLETED = "completed"


class TransportMode(StrEnum):
    PKW = "pkw"
    SPRINTER = "sprinter"
    NIGHTLINER = "nightliner"


class TourGoal(StrEnum):
    MAX_REVENUE = "max_revenue"
    MAX_UTILIZATION = "max_utilization"
    MIN_DISTANCE = "min_distance"
    PROMO_FOCUS = "promo_focus"


ConstraintWeights = dict[str, float]


class TourBase(BaseSchema):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    artist: str | None = Field(default=None, min_length=1, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    transport_mode: TransportMode | None = None
    travel_party_size: int = Field(default=1, ge=1)
    has_double_driver: bool = False
    goal: TourGoal | None = None
    constraint_weights: ConstraintWeights | None = None
    start_city: str | None = None
    end_city: str | None = None
    must_play_cities: list[str] = Field(default_factory=list)
    status: TourStatus = TourStatus.DRAFT


class TourCreate(TourBase):
    name: str = Field(..., min_length=1, max_length=200)
    artist: str = Field(..., min_length=1, max_length=200)
    start_date: date
    end_date: date
    transport_mode: TransportMode


class TourUpdate(TourBase):
    """Partial-Update — alle Felder optional."""


class TourRead(TourBase):
    id: UUID
    user_id: UUID
    name: str
    artist: str
    start_date: date
    end_date: date
    transport_mode: TransportMode
    travel_party_size: int
    status: TourStatus
    created_at: datetime
    updated_at: datetime


Tour = TourRead


class TourSummary(BaseSchema):
    id: UUID
    name: str
    artist: str
    start_date: date
    end_date: date
    status: TourStatus
    show_count: int = Field(default=0, ge=0)


class TourSummaryPage(BaseSchema):
    items: list[TourSummary]
    pagination: Pagination
