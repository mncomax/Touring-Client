"""ProposedChange-Schemas.

Alle LLM-generierten Writes gehen durch diese Tabelle. User muss
explizit approven/rejecten, bevor die Änderung auf die Ziel-Entity
angewendet wird (Propose-then-Confirm-Pattern).
"""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema, Pagination


class ProposedChangeSource(StrEnum):
    CHAT = "chat"
    ALERT = "alert"
    SOLVER = "solver"
    EXTRACTION = "extraction"


class ProposedChangeEntityType(StrEnum):
    TOUR = "tour"
    SHOW = "show"
    VENUE = "venue"
    EXTERNAL_EVENT = "external_event"


class ProposedChangeStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class ProposedChangeActionType(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    REORDER = "reorder"


class ProposedChangeAction(BaseSchema):
    action: ProposedChangeActionType
    field: str | None = None
    old_value: Any = None
    new_value: Any = None


class ProposedChangeRead(BaseSchema):
    id: UUID
    user_id: UUID
    source: ProposedChangeSource
    entity_type: ProposedChangeEntityType
    entity_id: UUID
    actions: list[ProposedChangeAction] = Field(default_factory=list)
    diff: dict[str, Any] | None = None
    rationale: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    status: ProposedChangeStatus = ProposedChangeStatus.PENDING
    user_comment: str | None = None
    resolved_at: datetime | None = None
    created_at: datetime


ProposedChange = ProposedChangeRead


class ProposedChangePage(BaseSchema):
    items: list[ProposedChangeRead]
    pagination: Pagination


class ProposedChangeReject(BaseSchema):
    reason: str | None = None
