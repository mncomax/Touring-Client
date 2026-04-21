"""ExternalEventRepository — Data-Access für die `external_events`-Tabelle.

External Events gehören direkt einem User (user_id FK), RLS schützt die Zeilen.
Alle Queries filtern explizit nach user_id (Defense-in-Depth).
"""
from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from fastapi import HTTPException, status
from supabase import AsyncClient

from app.repositories.base import BaseRepository
from app.schemas.external_event import (
    ExternalEventCreate,
    ExternalEventRead,
    ExternalEventType,
    ExternalEventUpdate,
)

_TABLE = "external_events"


class ExternalEventRepository(BaseRepository):
    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def list_events(
        self,
        user_id: UUID,
        type: ExternalEventType | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[ExternalEventRead], int]:
        """Liste aller External Events des Users, optional gefiltert."""
        query = (
            self._db.table(_TABLE)
            .select("*", count="exact")
            .eq("user_id", str(user_id))
        )
        if type is not None:
            query = query.eq("type", type.value)
        if date_from is not None:
            query = query.gte("date", date_from.isoformat())
        if date_to is not None:
            query = query.lte("date", date_to.isoformat())

        query = query.order("date", desc=False)
        query = self._apply_pagination(query, page, page_size)

        response = await query.execute()
        total = response.count or 0
        items = [ExternalEventRead.model_validate(row) for row in (response.data or [])]
        return items, total

    async def get_by_id(
        self, user_id: UUID, event_id: UUID
    ) -> ExternalEventRead | None:
        response = await (
            self._db.table(_TABLE)
            .select("*")
            .eq("id", str(event_id))
            .eq("user_id", str(user_id))
            .single()
            .execute()
        )
        if not response.data:
            return None
        return ExternalEventRead.model_validate(response.data)

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    async def create(
        self, user_id: UUID, data: ExternalEventCreate
    ) -> ExternalEventRead:
        payload = data.model_dump(exclude_none=True, mode="json")
        payload["user_id"] = str(user_id)

        response = await self._db.table(_TABLE).insert(payload).execute()
        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="External Event konnte nicht angelegt werden.",
            )
        return ExternalEventRead.model_validate(response.data[0])

    async def update(
        self, user_id: UUID, event_id: UUID, data: ExternalEventUpdate
    ) -> ExternalEventRead | None:
        payload = data.model_dump(exclude_none=True, mode="json")
        if not payload:
            return await self.get_by_id(user_id, event_id)

        payload["updated_at"] = datetime.utcnow().isoformat()

        response = await (
            self._db.table(_TABLE)
            .update(payload)
            .eq("id", str(event_id))
            .eq("user_id", str(user_id))
            .execute()
        )
        if not response.data:
            return None
        return ExternalEventRead.model_validate(response.data[0])

    async def delete(self, user_id: UUID, event_id: UUID) -> bool:
        existing = await self.get_by_id(user_id, event_id)
        if existing is None:
            return False

        response = await (
            self._db.table(_TABLE)
            .delete()
            .eq("id", str(event_id))
            .eq("user_id", str(user_id))
            .execute()
        )
        return bool(response.data)
