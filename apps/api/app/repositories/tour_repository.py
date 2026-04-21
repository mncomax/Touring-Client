"""TourRepository — Data-Access für die `tours`-Tabelle.

Alle Queries werden mit user_id gefiltert. RLS in Supabase ist
zusätzliche Absicherung (Defense-in-Depth), nicht primäre Kontrolle.
"""
from __future__ import annotations

import json
from datetime import datetime
from uuid import UUID

from fastapi import HTTPException, status
from supabase import AsyncClient

from app.repositories.base import BaseRepository
from app.schemas.tour import TourCreate, TourRead, TourStatus, TourSummary, TourUpdate
from app.schemas.tour_parameters import TourParameters

_TABLE = "tours"


class TourRepository(BaseRepository):
    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def list_tours(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 25,
        status: TourStatus | None = None,
    ) -> tuple[list[TourSummary], int]:
        """Paginierte Liste aller Touren eines Users inkl. Show-Anzahl."""
        query = (
            self._db.table(_TABLE)
            .select(
                "id, name, artist, start_date, end_date, status, "
                "shows(count)",
                count="exact",
            )
            .eq("user_id", str(user_id))
        )
        if status is not None:
            query = query.eq("status", status.value)
        query = query.order("start_date", desc=True)
        query = self._apply_pagination(query, page, page_size)

        response = await query.execute()
        total = response.count or 0

        items: list[TourSummary] = []
        for row in response.data or []:
            show_count = 0
            shows_meta = row.get("shows")
            if isinstance(shows_meta, list) and shows_meta:
                show_count = shows_meta[0].get("count", 0)
            items.append(
                TourSummary(
                    id=row["id"],
                    name=row["name"],
                    artist=row["artist"],
                    start_date=row["start_date"],
                    end_date=row["end_date"],
                    status=row["status"],
                    show_count=show_count,
                )
            )
        return items, total

    async def get_by_id(self, user_id: UUID, tour_id: UUID) -> TourRead | None:
        response = await (
            self._db.table(_TABLE)
            .select("*")
            .eq("id", str(tour_id))
            .eq("user_id", str(user_id))
            .single()
            .execute()
        )
        if not response.data:
            return None
        return TourRead.model_validate(response.data)

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    async def create(self, user_id: UUID, data: TourCreate) -> TourRead:
        payload = data.model_dump(exclude_none=True, mode="json")
        payload["user_id"] = str(user_id)

        response = await self._db.table(_TABLE).insert(payload).execute()
        if not response.data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Tour konnte nicht angelegt werden.",
            )
        return TourRead.model_validate(response.data[0])

    async def update(
        self, user_id: UUID, tour_id: UUID, data: TourUpdate
    ) -> TourRead | None:
        payload = data.model_dump(exclude_none=True, mode="json")
        if not payload:
            return await self.get_by_id(user_id, tour_id)

        payload["updated_at"] = datetime.utcnow().isoformat()
        response = await (
            self._db.table(_TABLE)
            .update(payload)
            .eq("id", str(tour_id))
            .eq("user_id", str(user_id))
            .execute()
        )
        if not response.data:
            return None
        return TourRead.model_validate(response.data[0])

    async def delete(self, user_id: UUID, tour_id: UUID) -> bool:
        """Löscht Tour + cascaded Shows (ON DELETE CASCADE in DB)."""
        response = await (
            self._db.table(_TABLE)
            .delete()
            .eq("id", str(tour_id))
            .eq("user_id", str(user_id))
            .execute()
        )
        return bool(response.data)

    async def update_parameters(
        self, user_id: UUID, tour_id: UUID, params: TourParameters
    ) -> TourRead | None:
        """Schreibt TourParameters als JSONB in `tours.parameters`."""
        payload = {
            "parameters": json.loads(params.model_dump_json()),
            "updated_at": datetime.utcnow().isoformat(),
        }
        response = await (
            self._db.table(_TABLE)
            .update(payload)
            .eq("id", str(tour_id))
            .eq("user_id", str(user_id))
            .execute()
        )
        if not response.data:
            return None
        return TourRead.model_validate(response.data[0])
