"""Common / shared Pydantic schemas.

Basis-Klassen, Pagination und RFC-7807-Error-Response. Wird von allen
Domain-Schemas importiert.
"""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class BaseSchema(BaseModel):
    """Gemeinsame Basis-Konfig für alle API-Schemas."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class CountryCode(StrEnum):
    DE = "DE"
    AT = "AT"
    CH = "CH"


class HealthStatusLiteral(StrEnum):
    OK = "ok"
    DEGRADED = "degraded"


class HealthStatus(BaseSchema):
    status: HealthStatusLiteral = HealthStatusLiteral.OK
    version: str


class UserRole(StrEnum):
    ADMIN = "admin"
    USER = "user"
    READ_ONLY = "read_only"


class UserTier(StrEnum):
    SOLO = "solo"
    AGENCY = "agency"
    PRO = "pro"


class UserProfile(BaseSchema):
    id: UUID
    email: str  # EmailStr benötigt pydantic[email] — plain str bis pydantic[email] in deps
    role: UserRole = UserRole.USER
    tier: UserTier = UserTier.SOLO
    created_at: datetime | None = None


class Pagination(BaseSchema):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=25, ge=1, le=100)
    total: int = Field(default=0, ge=0)


class ErrorItem(BaseSchema):
    loc: list[str] = Field(default_factory=list)
    msg: str
    type: str | None = None


class ErrorResponse(BaseSchema):
    """RFC 7807 Problem Details (application/problem+json)."""

    type: str | None = None
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    errors: list[ErrorItem] | None = None


PageMeta = Pagination
JsonDict = dict[str, Any]
