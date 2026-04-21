"""LLM-Chat-Schemas."""
from __future__ import annotations

from enum import StrEnum
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema
from app.schemas.proposed_change import ProposedChangeRead


class LlmChatRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class LlmChatMessage(BaseSchema):
    role: LlmChatRole
    content: str


class LlmChatUsage(BaseSchema):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0


class LlmChatRequest(BaseSchema):
    message: str = Field(..., min_length=1)
    tour_id: UUID | None = None
    history: list[LlmChatMessage] = Field(default_factory=list)


class LlmChatResponse(BaseSchema):
    message: str
    proposed_changes: list[ProposedChangeRead] = Field(default_factory=list)
    model: str | None = None
    usage: LlmChatUsage | None = None
