"""Alert-Schemas (Smart Alerts, Constraint-Violations)."""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema, Pagination


class AlertSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class AlertStatus(StrEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    IGNORED = "ignored"


class AlertType(StrEnum):
    DRIVING_TIME_EXCEEDED = "driving_time_exceeded"
    RADIUS_CONFLICT = "radius_conflict"
    UNREALISTIC_TRAVEL = "unrealistic_travel"
    MISSING_WEEKLY_REST = "missing_weekly_rest"
    CURFEW_VIOLATION = "curfew_violation"
    BREAK_EVEN_RISK = "break_even_risk"
    OTHER = "other"


class AlertRead(BaseSchema):
    id: UUID
    tour_id: UUID
    type: AlertType
    severity: AlertSeverity
    message: str
    related_entity_type: str | None = None
    related_entity_id: UUID | None = None
    proposed_solutions: list[dict[str, Any]] = Field(default_factory=list)
    status: AlertStatus = AlertStatus.OPEN
    resolved_at: datetime | None = None
    created_at: datetime


Alert = AlertRead


class AlertPage(BaseSchema):
    items: list[AlertRead]
    pagination: Pagination


class AlertResolve(BaseSchema):
    resolution_note: str | None = None
