"""Async-Job-Schemas (Solver, Extraction, Parsing)."""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema
from app.schemas.tour import ConstraintWeights


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class JobType(StrEnum):
    SOLVE_ROUTE = "solve_route"
    EXTRACT_DEAL = "extract_deal"
    PARSE_DOCUMENT = "parse_document"
    CALCULATE_PROXIMITY = "calculate_proximity"
    GEOCODE = "geocode"


class JobRead(BaseSchema):
    id: UUID
    user_id: UUID | None = None
    type: JobType
    payload: dict[str, Any] | None = None
    status: JobStatus = JobStatus.PENDING
    result: dict[str, Any] | None = None
    error: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


Job = JobRead


class JobAcceptedStatus(StrEnum):
    PENDING = "pending"


class JobAccepted(BaseSchema):
    """Response-Body bei 202 Accepted (Job-Trigger)."""

    job_id: UUID
    status: JobAcceptedStatus = JobAcceptedStatus.PENDING


class SolverRunRequest(BaseSchema):
    force: bool = False
    constraint_weights: ConstraintWeights | None = None
    time_limit_seconds: int = Field(default=30, ge=1, le=300)
