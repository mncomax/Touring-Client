"""Venue-Service — Business-Logic für Venue-CRUD und -Import."""
from __future__ import annotations

import csv
import io
import logging
from uuid import UUID

from app.repositories.venue_repository import VenueRepository
from app.schemas.venue import (
    VenueCreate,
    VenueImportError,
    VenueImportResult,
    VenueImportRow,
    VenuePage,
    VenueRead,
    VenueUpdate,
)
from app.schemas.common import Pagination

logger = logging.getLogger(__name__)

# Tolerante Spaltennamen-Mappings (case-insensitive, DE + EN)
_COLUMN_MAP: dict[str, str] = {
    "name": "name",
    "address": "address",
    "adresse": "address",
    "city": "city",
    "stadt": "city",
    "ort": "city",
    "country": "country",
    "land": "country",
    "postal_code": "postal_code",
    "postcode": "postal_code",
    "plz": "postal_code",
    "postleitzahl": "postal_code",
    "capacity": "capacity",
    "kapazitaet": "capacity",
    "kapazität": "capacity",
    "fassungsvermögen": "capacity",
    "fassungsvermoegen": "capacity",
    "rent_amount": "rent_amount",
    "miete": "rent_amount",
    "mietbetrag": "rent_amount",
    "radius_clause_km": "radius_clause_km",
    "radius": "radius_clause_km",
    "radiusklausel": "radius_clause_km",
    "notes": "notes",
    "notizen": "notes",
    "bemerkungen": "notes",
    "anmerkungen": "notes",
}

_MIME_CSV = "text/csv"
_MIME_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
_MIME_XLS = "application/vnd.ms-excel"


class VenueService:
    """Vermittelt zwischen Router und VenueRepository.

    Enthält Parse-Logik für CSV/XLSX-Imports; alle Persistenz-Ops delegiert
    er ans Repository.
    """

    def __init__(self, repo: VenueRepository) -> None:
        self._repo = repo

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    async def list_venues(
        self,
        user_id: UUID,
        page: int = 1,
        page_size: int = 25,
        city: str | None = None,
        country: str | None = None,
        search: str | None = None,
    ) -> VenuePage:
        items, total = await self._repo.list_venues(
            user_id, page, page_size, city=city, country=country, search=search
        )
        return VenuePage(
            items=items,
            pagination=Pagination(page=page, page_size=page_size, total=total),
        )

    async def get_venue(self, user_id: UUID, venue_id: UUID) -> VenueRead | None:
        return await self._repo.get_by_id(user_id, venue_id)

    async def create_venue(self, user_id: UUID, data: VenueCreate) -> VenueRead:
        return await self._repo.create(user_id, data)

    async def update_venue(
        self, user_id: UUID, venue_id: UUID, data: VenueUpdate
    ) -> VenueRead | None:
        return await self._repo.update(user_id, venue_id, data)

    async def delete_venue(self, user_id: UUID, venue_id: UUID) -> bool:
        return await self._repo.delete(user_id, venue_id)

    # ------------------------------------------------------------------
    # Import
    # ------------------------------------------------------------------

    async def import_venues(
        self,
        user_id: UUID,
        file_content: bytes,
        mime_type: str,
        dry_run: bool = False,
    ) -> VenueImportResult:
        """CSV oder XLSX parsen, validieren und bulk-importieren.

        Bei dry_run=True wird nicht in die DB geschrieben; nur die
        Validierungsergebnisse werden zurückgegeben.
        """
        if mime_type in (_MIME_XLSX, _MIME_XLS) or mime_type == "application/octet-stream":
            rows, parse_errors = self._parse_xlsx(file_content)
        else:
            rows, parse_errors = self._parse_csv(file_content)

        total = len(rows) + len(parse_errors)

        if dry_run:
            return VenueImportResult(
                total_rows=total,
                imported=0,
                failed=len(parse_errors),
                errors=parse_errors,
                dry_run=True,
            )

        if not rows:
            return VenueImportResult(
                total_rows=total,
                imported=0,
                failed=len(parse_errors),
                errors=parse_errors,
            )

        result = await self._repo.import_bulk(user_id, rows)
        # Parse-Fehler mit DB-Fehlern zusammenführen
        all_errors = parse_errors + result.errors
        return VenueImportResult(
            total_rows=total,
            imported=result.imported,
            failed=len(all_errors),
            errors=all_errors,
        )

    # ------------------------------------------------------------------
    # Parsing (CSV / XLSX)
    # ------------------------------------------------------------------

    def _parse_csv(
        self, content: bytes
    ) -> tuple[list[VenueImportRow], list[VenueImportError]]:
        """CSV-Inhalt in VenueImportRow-Liste + Fehler-Liste umwandeln."""
        text = content.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        return self._parse_rows(list(reader))

    def _parse_xlsx(
        self, content: bytes
    ) -> tuple[list[VenueImportRow], list[VenueImportError]]:
        """XLSX-Inhalt in VenueImportRow-Liste + Fehler-Liste umwandeln."""
        try:
            import openpyxl  # lazy import — openpyxl ist optional für den Rest des Systems

            wb = openpyxl.load_workbook(filename=io.BytesIO(content), read_only=True, data_only=True)
            ws = wb.active
            if ws is None:
                return [], [VenueImportError(row_number=0, reason="Leere XLSX-Datei")]

            rows_raw: list[dict[str, str]] = []
            headers: list[str] = []
            for row_idx, row in enumerate(ws.iter_rows(values_only=True)):
                if row_idx == 0:
                    headers = [str(cell).strip() if cell is not None else "" for cell in row]
                else:
                    row_dict = {
                        headers[i]: str(cell).strip() if cell is not None else ""
                        for i, cell in enumerate(row)
                        if i < len(headers)
                    }
                    rows_raw.append(row_dict)
            wb.close()
            return self._parse_rows(rows_raw)
        except ImportError:
            return [], [
                VenueImportError(
                    row_number=0,
                    reason="XLSX-Import nicht verfügbar (openpyxl fehlt)",
                )
            ]

    def _parse_rows(
        self, raw_rows: list[dict[str, str]]
    ) -> tuple[list[VenueImportRow], list[VenueImportError]]:
        """Normalisierte Zeilen in VenueImportRow validieren."""
        valid: list[VenueImportRow] = []
        errors: list[VenueImportError] = []

        for line_num, raw in enumerate(raw_rows, start=2):  # Zeile 1 = Header
            normalized = self._normalize_row(raw)
            try:
                row = VenueImportRow.model_validate(normalized)
                valid.append(row)
            except Exception as exc:  # noqa: BLE001
                errors.append(
                    VenueImportError(
                        row_number=line_num,
                        reason=str(exc),
                        data=normalized,
                    )
                )
        return valid, errors

    @staticmethod
    def _normalize_row(raw: dict[str, str]) -> dict[str, object]:
        """Normalisiert Spaltennamen und konvertiert Werte."""
        out: dict[str, object] = {}
        for col, val in raw.items():
            normalized_col = col.strip().lower().replace(" ", "_").replace("-", "_")
            # Umlaute normalisieren für DE-Mappings
            normalized_col = (
                normalized_col
                .replace("ä", "ae")
                .replace("ö", "oe")
                .replace("ü", "ue")
                .replace("ß", "ss")
            )
            mapped = _COLUMN_MAP.get(normalized_col)
            if mapped is None:
                continue
            stripped = val.strip() if isinstance(val, str) else val
            if stripped == "" or stripped is None:
                continue
            # Numerische Felder casten
            if mapped in ("capacity", "radius_clause_km"):
                try:
                    out[mapped] = int(float(stripped))
                except (ValueError, TypeError):
                    out[mapped] = stripped
            elif mapped == "rent_amount":
                try:
                    out[mapped] = float(str(stripped).replace(",", "."))
                except (ValueError, TypeError):
                    out[mapped] = stripped
            else:
                out[mapped] = stripped
        return out
