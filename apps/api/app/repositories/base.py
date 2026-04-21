"""Basis-Repository mit gemeinsamen Helper-Methoden.

Alle Domain-Repositories erben von BaseRepository und erhalten dadurch
den Supabase-Client sowie Pagination- und Error-Handling-Utilities.
"""
from typing import Any

from supabase import AsyncClient


class BaseRepository:
    def __init__(self, client: AsyncClient) -> None:
        self._client = client

    def _handle_error(self, result: Any) -> Any:
        """Wirft RuntimeError bei Supabase-Fehlern, gibt sonst result.data zurück."""
        if result.data is None and hasattr(result, "error") and result.error:
            msg: str = getattr(result.error, "message", str(result.error))
            raise RuntimeError(f"DB-Fehler: {msg}")
        return result.data  # type: ignore[no-any-return]

    def _paginate(self, query: Any, page: int, page_size: int) -> Any:
        """Fügt LIMIT/OFFSET-Paginierung an eine Supabase-Query an."""
        offset = (page - 1) * page_size
        return query.range(offset, offset + page_size - 1)
