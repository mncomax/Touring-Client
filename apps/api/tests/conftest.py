"""Gemeinsame Test-Fixtures für alle Tests."""
from __future__ import annotations

import io

import pytest


# ---------------------------------------------------------------------------
# Minimales PDF erzeugen (ohne externe Abhängigkeiten, nur raw-bytes)
# ---------------------------------------------------------------------------


def _make_minimal_pdf(text: str) -> bytes:
    """Erstellt ein minimales, valides PDF-1.4 mit dem gegebenen Text.

    Erzeugt korrekte xref-Tabelle + Trailer, sodass pypdf es parsen kann.
    """
    lines = text.split("\n")

    # Content-Stream aufbauen
    content_parts = ["BT", "/F1 12 Tf", "50 750 Td"]
    for i, line in enumerate(lines):
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if i == 0:
            content_parts.append(f"({safe}) Tj")
        else:
            content_parts.append(f"0 -20 Td ({safe}) Tj")
    content_parts.append("ET")
    stream_bytes = "\n".join(content_parts).encode("latin-1")
    stream_len = len(stream_bytes)

    obj1 = b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    obj2 = b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    obj3 = (
        b"3 0 obj\n"
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]\n"
        b"   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\n"
        b"endobj\n"
    )
    obj4 = (
        f"4 0 obj\n<< /Length {stream_len} >>\nstream\n".encode("ascii")
        + stream_bytes
        + b"\nendstream\nendobj\n"
    )
    obj5 = b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"

    objs = [obj1, obj2, obj3, obj4, obj5]

    header = b"%PDF-1.4\n"
    body = header
    offsets: list[int] = []
    for obj in objs:
        offsets.append(len(body))
        body += obj

    xref_offset = len(body)
    n = len(objs) + 1
    xref_lines = [f"xref\n0 {n}\n", "0000000000 65535 f \n"]
    for offset in offsets:
        xref_lines.append(f"{offset:010d} 00000 n \n")

    trailer_str = (
        f"trailer\n<< /Size {n} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
    )

    return body + "".join(xref_lines).encode("ascii") + trailer_str.encode("ascii")


@pytest.fixture(scope="session")
def test_pdf_bytes() -> bytes:
    """Minimales PDF mit Venue-Contract-Inhalt."""
    return _make_minimal_pdf("Test Venue Contract\nFee: 500 EUR")


@pytest.fixture(scope="session")
def test_venue_pdf_path(tmp_path_factory: pytest.TempPathFactory, test_pdf_bytes: bytes) -> str:
    """Schreibt das Test-PDF in tests/fixtures/test_venue.pdf und gibt den Pfad zurück."""
    import pathlib

    fixtures_dir = pathlib.Path(__file__).parent / "fixtures"
    fixtures_dir.mkdir(exist_ok=True)
    pdf_path = fixtures_dir / "test_venue.pdf"
    pdf_path.write_bytes(test_pdf_bytes)
    return str(pdf_path)
