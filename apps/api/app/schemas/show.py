"""Show-Schemas."""
from __future__ import annotations

from datetime import date as date_type
from datetime import datetime, time
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema, Pagination


class ShowStatus(StrEnum):
    TENTATIVE = "tentative"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class OffDayReason(StrEnum):
    WEEKLY_REST = "weekly_rest"
    TRAVEL = "travel"
    PROMOTION = "promotion"
    OTHER = "other"


class ShowBase(BaseSchema):
    tour_id: UUID | None = None
    venue_id: UUID | None = None
    date: date_type | None = None
    doors_time: time | None = None
    show_start_time: time | None = None
    expected_end_time: time | None = None
    status: ShowStatus = ShowStatus.TENTATIVE
    deal_snapshot: dict[str, Any] | None = None
    expected_ticket_sales: int | None = Field(default=None, ge=0)
    ticket_price: float | None = Field(default=None, ge=0)
    expected_revenue: float | None = Field(default=None, ge=0)
    is_off_day: bool = False
    off_day_reason: OffDayReason | None = None
    hotel_booked: bool = False


class ShowCreate(ShowBase):
    tour_id: UUID
    date: date_type


class ShowUpdate(ShowBase):
    """Partial-Update — alle Felder optional."""


class ShowRead(ShowBase):
    id: UUID
    tour_id: UUID
    date: date_type
    status: ShowStatus
    is_off_day: bool
    created_at: datetime
    updated_at: datetime


Show = ShowRead


class ShowPage(BaseSchema):
    items: list[ShowRead]
    pagination: Pagination
