"""Domain-Exceptions für Dokument-Verwaltung und Storage."""
from __future__ import annotations

_MAX_SIZE_MB = 25


class DocumentError(Exception):
    """Basis-Exception für alle Dokument-Fehler."""


class DocumentNotFoundError(DocumentError):
    """Dokument wurde nicht gefunden."""

    def __init__(self, document_id: str) -> None:
        self.document_id = document_id
        super().__init__(f"Dokument '{document_id}' nicht gefunden.")


class DocumentParseError(DocumentError):
    """Text-Extraktion aus Dokument fehlgeschlagen."""

    def __init__(self, filename: str, reason: str) -> None:
        self.filename = filename
        self.reason = reason
        super().__init__(f"Fehler beim Parsen von '{filename}': {reason}")


class StorageError(DocumentError):
    """Fehler bei Supabase-Storage-Operationen."""

    def __init__(self, operation: str, path: str, reason: str) -> None:
        self.operation = operation
        self.path = path
        self.reason = reason
        super().__init__(f"Storage-Fehler [{operation}] '{path}': {reason}")


class FileTooLargeError(DocumentError):
    """Datei überschreitet die erlaubte Maximalgröße."""

    MAX_SIZE_BYTES: int = _MAX_SIZE_MB * 1024 * 1024

    def __init__(self, size_bytes: int) -> None:
        self.size_bytes = size_bytes
        super().__init__(
            f"Datei zu groß: {size_bytes / 1_048_576:.1f} MB "
            f"(Maximum: {_MAX_SIZE_MB} MB)."
        )


class UnsupportedMimeTypeError(DocumentError):
    """MIME-Type wird nicht unterstützt."""

    def __init__(self, mime_type: str) -> None:
        self.mime_type = mime_type
        super().__init__(f"MIME-Type '{mime_type}' wird nicht unterstützt.")
