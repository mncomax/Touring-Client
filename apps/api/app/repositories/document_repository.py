"""DocumentRepository — Data-Access für Dokument-Entitäten.

Alle DB-Calls laufen über den Supabase AsyncClient.
Storage-Operationen (Upload, Download, Delete) werden ebenfalls hier gebündelt,
damit der Service-Layer frei von Low-Level-I/O bleibt.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

import structlog
from supabase import AsyncClient

from app.repositories.base import BaseRepository
from app.schemas.document import DocumentRead, ExtractionStatus
from app.services.exceptions import DocumentNotFoundError, StorageError

_logger = structlog.get_logger(__name__)

_TABLE = "documents"
_BUCKET = "documents"


class DocumentRepository(BaseRepository):
    """CRUD + Storage für die `documents`-Tabelle."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    async def list_documents(
        self,
        user_id: UUID,
        venue_id: UUID | None = None,
    ) -> list[DocumentRead]:
        q = (
            self._client.table(_TABLE)
            .select("*")
            .eq("user_id", str(user_id))
        )
        if venue_id is not None:
            q = q.eq("related_entity_id", str(venue_id)).eq(
                "related_entity_type", "venue"
            )
        result = await q.execute()
        return [DocumentRead.model_validate(row) for row in result.data]

    async def get_by_id(
        self,
        user_id: UUID,
        doc_id: UUID,
    ) -> DocumentRead | None:
        result = await (
            self._client.table(_TABLE)
            .select("*")
            .eq("id", str(doc_id))
            .eq("user_id", str(user_id))
            .limit(1)
            .execute()
        )
        if not result.data:
            return None
        return DocumentRead.model_validate(result.data[0])

    async def get_by_id_internal(self, doc_id: UUID) -> DocumentRead | None:
        """Für interne Aufrufe (Celery-Tasks) ohne User-Filterung."""
        result = await (
            self._client.table(_TABLE)
            .select("*")
            .eq("id", str(doc_id))
            .limit(1)
            .execute()
        )
        if not result.data:
            return None
        return DocumentRead.model_validate(result.data[0])

    # ------------------------------------------------------------------
    # Mutations
    # ------------------------------------------------------------------

    async def create(self, user_id: UUID, data: dict[str, object]) -> DocumentRead:
        payload = {"user_id": str(user_id), **data}
        result = await self._client.table(_TABLE).insert(payload).execute()
        return DocumentRead.model_validate(result.data[0])

    async def update_status(
        self,
        doc_id: UUID,
        status: ExtractionStatus,
        parsed_at: datetime | None = None,
    ) -> DocumentRead:
        update: dict[str, object] = {"extraction_status": status.value}
        if parsed_at is not None:
            update["parsed_at"] = parsed_at.isoformat()
        result = await (
            self._client.table(_TABLE)
            .update(update)
            .eq("id", str(doc_id))
            .execute()
        )
        if not result.data:
            raise DocumentNotFoundError(str(doc_id))
        return DocumentRead.model_validate(result.data[0])

    async def delete(self, user_id: UUID, doc_id: UUID) -> bool:
        """Löscht Dokument aus DB und Supabase Storage."""
        doc = await self.get_by_id(user_id, doc_id)
        if doc is None:
            return False

        # Storage zuerst (Fehler soll DB-Löschung verhindern)
        try:
            await self._client.storage.from_(_BUCKET).remove([doc.storage_path])
        except Exception as exc:
            _logger.warning(
                "document.storage.delete_failed",
                doc_id=str(doc_id),
                path=doc.storage_path,
                reason=str(exc),
            )
            raise StorageError("delete", doc.storage_path, str(exc)) from exc

        await (
            self._client.table(_TABLE)
            .delete()
            .eq("id", str(doc_id))
            .eq("user_id", str(user_id))
            .execute()
        )
        _logger.info("document.deleted", doc_id=str(doc_id), user_id=str(user_id))
        return True

    # ------------------------------------------------------------------
    # Storage helpers (werden vom DocumentService genutzt)
    # ------------------------------------------------------------------

    async def upload_to_storage(
        self,
        storage_path: str,
        file_bytes: bytes,
        mime_type: str,
    ) -> None:
        try:
            await self._client.storage.from_(_BUCKET).upload(
                storage_path,
                file_bytes,
                {"content-type": mime_type, "upsert": "false"},
            )
        except Exception as exc:
            raise StorageError("upload", storage_path, str(exc)) from exc

    async def download_from_storage(self, storage_path: str) -> bytes:
        try:
            data: bytes = await self._client.storage.from_(_BUCKET).download(
                storage_path
            )
            return data
        except Exception as exc:
            raise StorageError("download", storage_path, str(exc)) from exc

    # ------------------------------------------------------------------
    # Job helper (direkt in jobs-Tabelle schreiben ohne eigenes Repo)
    # ------------------------------------------------------------------

    async def create_job(self, payload: dict[str, object]) -> dict[str, object]:
        result = await self._client.table("jobs").insert(payload).execute()
        return dict(result.data[0])  # type: ignore[arg-type]

    async def update_job(
        self, job_id: str, updates: dict[str, object]
    ) -> None:
        await (
            self._client.table("jobs")
            .update(updates)
            .eq("id", job_id)
            .execute()
        )

    async def update_raw_text(self, doc_id: UUID, raw_text: str) -> None:
        await (
            self._client.table(_TABLE)
            .update({"raw_text": raw_text})
            .eq("id", str(doc_id))
            .execute()
        )
