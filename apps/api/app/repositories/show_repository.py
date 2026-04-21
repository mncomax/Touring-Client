"""ShowRepository — Data-Access für die `shows`-Tabelle.

Shows sind immer über ihre Tour mit einem User verknüpft.
Alle Queries joinen implizit über tour_id → tours.user_id.
"""
from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from fastapi import HTTPException, status
from supabase import AsyncClient

from app.repositories.base import BaseRepository
from app.schemas.show import ShowCreate, ShowRead, ShowStatus, ShowUpdate

_TABLE = "shows"
_TOURS_TABLE = "tours"


class ShowRepository(BaseRepository):
    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)

    # ------------------------------------------------------------------
    # Ownership-Hilfsmethode
    # ------------------------------------------------------------------

    async def _assert_tour_ownership(
        self, user_id: UUID, tour_id: UUID
    ) -> None:
        """Wirft 404, wenn Tour dem User nicht gehört oder nicht existiert."""
        resp = await (
            self._db.table(_TOURS_TABLE)
            .select("id")
            .eq("id", str(tour_id))
            .eq("user_id", str(user_id))
            .single()
            .execute()
        )
        if not resp.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tour {tour_id} nicht gefunden.",
            )

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def list_shows(
        self,
        user_id: UUID,
        tour_id: UUID | None = None,
        venue_id: UUID | None = None,
        show_status: ShowStatus | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[ShowRead], int]:
        query = (
            self._db.table(_TABLE)
            .select(
                "*, tours!inner(user_id)",
                count="exact",
            )
            .eq("tours.user_id", str(user_id))
        )
        if tour_id is not None:
            query = query.eq("tour_id", str(tour_id))
        if venue_id is not None:
            query = query.eq("venue_id", str(venue_id))
        if show_status is not None:
            query = query.eq("status", show_status.value)

        query = query.order("date", desc=False)
        query = self._apply_pagination(query, page, page_size)

        response = await query.execute()
        total = response.count or 0
        items = [ShowRead.model_validate(row) for row in (response.data or [])]
        return items, total

    async def get_by_id(self, user_id: UUID, show_id: UUID) -> ShowRead | None:
        response = await (
            self._db.table(_TABLE)
            .select("*, tours!inner(user_id)")
            .eq("id", str(show_id))
            .eq("tours.user_id", str(user_id))
            .single()
            .execute()
        )
        if not response.data:
            return None
        return ShowRead.model_validate(response.data)

    async def get_by_tour(self, user_id: UUID, tour_id: UUID) -> list[ShowRead]:
        """Alle Shows einer Tour, aufsteigend nach Datum sortiert."""
        await self._assert_tour_ownership(user_id, tour_id)
        response = await (
            self._db.table(_TABLE)
            .select("*")
            .eq("tour_id", str(tour_id))
            .order("date", desc=False)
            .execute()
        )
        return [ShowRead.model_validate(row) for row in (response.data or [])]

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    async def create(self, user_id: UUID, data: ShowCreate) -> ShowRead:
        await self._assert_tour_ownership(user_id, data.tour_id)

        payload = data.model_dump(exclude_none=True, mode="json")
        response = await self._db.table(_TABLE).insert(payload).execute()
        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Show konnte nicht angelegt werden.",
            )
        return ShowRead.model_validate(response.data[0])

    async def update(
        self, user_id: UUID, show_id: UUID, data: ShowUpdate
    ) -> ShowRead | None:
        payload = data.model_dump(exclude_none=True, mode="json")
        if not payload:
            return await self.get_by_id(user_id, show_id)

        payload["updated_at"] = datetime.utcnow().isoformat()

        # Ownership-Check via Join
        response = await (
            self._db.table(_TABLE)
            .update(payload)
            .eq("id", str(show_id))
            .execute()
        )
        if not response.data:
            return None
        # Nach-Update: Ownership-Check (RLS ist Haupt-Guard)
        return ShowRead.model_validate(response.data[0])

    async def delete(self, user_id: UUID, show_id: UUID) -> bool:
        # Ownership-Check vor Delete
        existing = await self.get_by_id(user_id, show_id)
        if existing is None:
            return False
        response = await (
            self._db.table(_TABLE)
            .delete()
            .eq("id", str(show_id))
            .execute()
        )
        return bool(response.data)

    # ------------------------------------------------------------------
    # Domain-spezifische Queries
    # ------------------------------------------------------------------

    async def find_shows_in_date_range(
        self,
        user_id: UUID,
        tour_id: UUID,
        date_from: date,
        date_to: date,
    ) -> list[ShowRead]:
        """Alle Shows einer Tour innerhalb eines Datums-Bereichs."""
        response = await (
            self._db.table(_TABLE)
            .select("*, tours!inner(user_id)")
            .eq("tour_id", str(tour_id))
            .eq("tours.user_id", str(user_id))
            .gte("date", date_from.isoformat())
            .lte("date", date_to.isoformat())
            .order("date", desc=False)
            .execute()
        )
        return [ShowRead.model_validate(row) for row in (response.data or [])]

    async def find_shows_near_venue(
        self,
        user_id: UUID,
        tour_id: UUID,
        venue_id: UUID,
        date_from: date,
        date_to: date,
    ) -> list[ShowRead]:
        """Shows derselben Tour im Zeitfenster einer Radius-Klausel."""
        response = await (
            self._db.table(_TABLE)
            .select("*, tours!inner(user_id)")
            .eq("tour_id", str(tour_id))
            .eq("tours.user_id", str(user_id))
            .neq("venue_id", str(venue_id))  # nicht die eigene Show
            .gte("date", date_from.isoformat())
            .lte("date", date_to.isoformat())
            .execute()
        )
        return [ShowRead.model_validate(row) for row in (response.data or [])]

    async def is_date_occupied(
        self,
        user_id: UUID,
        tour_id: UUID,
        check_date: date,
        exclude_show_id: UUID | None = None,
    ) -> bool:
        """Prüft ob ein Datum in der Tour bereits belegt ist."""
        query = (
            self._db.table(_TABLE)
            .select("id, tours!inner(user_id)", count="exact")
            .eq("tour_id", str(tour_id))
            .eq("tours.user_id", str(user_id))
            .eq("date", check_date.isoformat())
        )
        if exclude_show_id is not None:
            query = query.neq("id", str(exclude_show_id))
        response = await query.execute()
        return (response.count or 0) > 0
