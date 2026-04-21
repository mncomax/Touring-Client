"""VenueRepository — Data-Access für die `venues`-Tabelle.

Venues gehören direkt einem User. RLS + explizite user_id-Filter.
"""
from __future__ import annotations

from uuid import UUID

from supabase import AsyncClient

from app.repositories.base import BaseRepository
from app.schemas.venue import VenueRead

_TABLE = "venues"


class VenueRepository(BaseRepository):
    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)

    async def get_by_ids(
        self, user_id: UUID, venue_ids: list[UUID]
    ) -> list[VenueRead]:
        """Lädt mehrere Venues anhand ihrer IDs (alle müssen dem User gehören)."""
        if not venue_ids:
            return []

        response = await (
            self._db.table(_TABLE)
            .select("*")
            .eq("user_id", str(user_id))
            .in_("id", [str(v) for v in venue_ids])
            .execute()
        )
        return [VenueRead.model_validate(row) for row in (response.data or [])]

    async def get_by_id(self, user_id: UUID, venue_id: UUID) -> VenueRead | None:
        response = await (
            self._db.table(_TABLE)
            .select("*")
            .eq("id", str(venue_id))
            .eq("user_id", str(user_id))
            .single()
            .execute()
        )
        if not response.data:
            return None
        return VenueRead.model_validate(response.data)
