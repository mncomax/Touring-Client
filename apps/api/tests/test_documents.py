"""Tests für Document-Upload, Text-Extraktion und Job-Trigger (Wave 2e)."""
from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth.dependencies import get_current_user
from app.auth.schemas import UserContext
from app.main import app
from app.repositories.document_repository import DocumentRepository
from app.routers.documents import _build_service
from app.schemas.common import UserRole
from app.schemas.document import DocumentRead, DocumentType, ExtractionStatus, RelatedEntityType
from app.schemas.job import JobRead, JobStatus, JobType
from app.services.document_service import DocumentService, _extract_csv, _extract_pdf
from app.services.exceptions import FileTooLargeError, UnsupportedMimeTypeError

# ---------------------------------------------------------------------------
# Shared Konstanten
# ---------------------------------------------------------------------------

_USER_ID = UUID("00000000-0000-0000-0000-000000000001")
_DOC_ID = UUID("11111111-1111-1111-1111-111111111111")
_JOB_ID = UUID("22222222-2222-2222-2222-222222222222")

_MOCK_USER = UserContext(
    user_id=_USER_ID,
    email="test@touring.local",
    role=UserRole.USER,
)

# ---------------------------------------------------------------------------
# Hilfs-Factory-Funktionen
# ---------------------------------------------------------------------------


def _make_doc_read(**overrides: Any) -> DocumentRead:
    defaults: dict[str, Any] = {
        "id": _DOC_ID,
        "user_id": _USER_ID,
        "filename": "contract.pdf",
        "storage_path": f"{_USER_ID}/documents/abc-contract.pdf",
        "file_size_bytes": 1024,
        "mime_type": "application/pdf",
        "document_type": DocumentType.VENUE_CONTRACT,
        "related_entity_type": None,
        "related_entity_id": None,
        "raw_text": None,
        "extraction_status": ExtractionStatus.PENDING,
        "uploaded_at": datetime.now(tz=timezone.utc),
    }
    defaults.update(overrides)
    return DocumentRead.model_validate(defaults)


def _make_job_read(**overrides: Any) -> JobRead:
    defaults: dict[str, Any] = {
        "id": _JOB_ID,
        "user_id": _USER_ID,
        "type": JobType.PARSE_DOCUMENT,
        "payload": {"document_id": str(_DOC_ID), "user_id": str(_USER_ID)},
        "status": JobStatus.PENDING,
        "result": None,
        "error": None,
        "started_at": None,
        "completed_at": None,
        "created_at": datetime.now(tz=timezone.utc),
    }
    defaults.update(overrides)
    return JobRead.model_validate(defaults)


def _make_repo() -> MagicMock:
    repo = MagicMock(spec=DocumentRepository)
    repo.upload_to_storage = AsyncMock(return_value=None)
    repo.download_from_storage = AsyncMock(return_value=b"")
    repo.create = AsyncMock(return_value=_make_doc_read())
    repo.get_by_id = AsyncMock(return_value=_make_doc_read())
    repo.get_by_id_internal = AsyncMock(return_value=_make_doc_read())
    repo.list_documents = AsyncMock(return_value=[_make_doc_read()])
    repo.delete = AsyncMock(return_value=True)
    repo.update_status = AsyncMock(return_value=_make_doc_read())
    repo.create_job = AsyncMock(
        return_value={
            "id": str(_JOB_ID),
            "user_id": str(_USER_ID),
            "type": JobType.PARSE_DOCUMENT.value,
            "payload": {"document_id": str(_DOC_ID)},
            "status": JobStatus.PENDING.value,
            "result": None,
            "error": None,
            "started_at": None,
            "completed_at": None,
            "created_at": datetime.now(tz=timezone.utc).isoformat(),
        }
    )
    return repo


def _make_service(repo: MagicMock) -> DocumentService:
    return DocumentService(repo)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_repo() -> MagicMock:
    return _make_repo()


@pytest.fixture()
def mock_service(mock_repo: MagicMock) -> DocumentService:
    return _make_service(mock_repo)


@pytest.fixture()
def test_client(mock_service: DocumentService) -> TestClient:
    """TestClient mit überschriebener Auth + Service-Dependency."""
    app.dependency_overrides[get_current_user] = lambda: _MOCK_USER
    app.dependency_overrides[_build_service] = lambda: mock_service
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


# ===========================================================================
# Upload Happy-Path (PDF, mock Storage)
# ===========================================================================


def test_upload_pdf_happy_path(test_client: TestClient) -> None:
    response = test_client.post(
        "/documents/upload",
        files={"file": ("contract.pdf", io.BytesIO(b"%PDF-1.4 minimal"), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["filename"] == "contract.pdf"
    assert body["mime_type"] == "application/pdf"
    assert body["extraction_status"] == ExtractionStatus.PENDING.value


# ===========================================================================
# File zu groß → 413
# ===========================================================================


def test_upload_file_too_large(test_client: TestClient, mock_service: DocumentService) -> None:
    oversized_bytes = b"x" * (26 * 1024 * 1024)  # 26 MB > 25 MB Limit

    with patch.object(
        mock_service,
        "upload_document",
        side_effect=FileTooLargeError(len(oversized_bytes)),
    ):
        response = test_client.post(
            "/documents/upload",
            files={"file": ("big.pdf", io.BytesIO(oversized_bytes), "application/pdf")},
        )
    assert response.status_code == 413
    assert "zu groß" in response.json()["detail"] or "groß" in response.json()["detail"]


# ===========================================================================
# Ungültiger MIME-Type → 422
# ===========================================================================


def test_upload_invalid_mime_type(test_client: TestClient, mock_service: DocumentService) -> None:
    with patch.object(
        mock_service,
        "upload_document",
        side_effect=UnsupportedMimeTypeError("image/jpeg"),
    ):
        response = test_client.post(
            "/documents/upload",
            files={"file": ("photo.jpg", io.BytesIO(b"\xff\xd8"), "image/jpeg")},
        )
    assert response.status_code == 422
    assert "image/jpeg" in response.json()["detail"]


# ===========================================================================
# extract_text aus echtem kleinen PDF (pypdf-Parsing)
# ===========================================================================


def test_extract_text_from_real_pdf(test_pdf_bytes: bytes) -> None:
    """Testet _extract_pdf direkt gegen ein programmatisch erzeugtes minimales PDF."""
    text = _extract_pdf(test_pdf_bytes, "test_venue.pdf")
    assert "Test Venue Contract" in text
    assert "500" in text  # "Fee: 500 EUR"


# ===========================================================================
# extract_text aus CSV-String
# ===========================================================================


def test_extract_text_from_csv() -> None:
    csv_content = b"name,city,capacity\nHamburger Hof,Hamburg,500\nLive Music Club,Berlin,300\n"
    text = _extract_csv(csv_content, "venues.csv")
    assert "Hamburger Hof" in text
    assert "Hamburg" in text
    assert "500" in text
    assert "Live Music Club" in text


# ===========================================================================
# extract_text über Service (PDF, Storage gemockt)
# ===========================================================================


@pytest.mark.asyncio
async def test_service_extract_text_pdf(test_pdf_bytes: bytes) -> None:
    repo = _make_repo()
    repo.download_from_storage = AsyncMock(return_value=test_pdf_bytes)
    repo.get_by_id_internal = AsyncMock(
        return_value=_make_doc_read(mime_type="application/pdf", filename="test_venue.pdf")
    )
    service = _make_service(repo)

    text = await service.extract_text(_DOC_ID)
    assert "Test Venue Contract" in text
    assert "500" in text


# ===========================================================================
# trigger_extraction_job → Job-Eintrag in DB + Celery-Task gecalled
# ===========================================================================


@pytest.mark.asyncio
async def test_trigger_extraction_job_creates_job_and_enqueues_task() -> None:
    repo = _make_repo()
    service = _make_service(repo)

    with patch("app.tasks.celery_app.celery_app") as mock_celery:
        mock_celery.send_task = MagicMock(return_value=MagicMock(id="celery-task-id"))
        job = await service.trigger_extraction_job(_USER_ID, _DOC_ID)

    # Job-Eintrag wurde in DB erstellt
    repo.create_job.assert_awaited_once()
    created_payload: dict[str, Any] = repo.create_job.call_args[0][0]
    assert created_payload["type"] == JobType.PARSE_DOCUMENT.value
    assert created_payload["status"] == JobStatus.PENDING.value

    # Celery-Task mit korrekten kwargs enqueuet
    mock_celery.send_task.assert_called_once()
    _, send_kwargs = mock_celery.send_task.call_args
    task_kwargs: dict[str, str] = send_kwargs["kwargs"]
    assert task_kwargs["document_id"] == str(_DOC_ID)
    assert task_kwargs["user_id"] == str(_USER_ID)

    # Rückgabe ist ein valides JobRead-Objekt
    assert job.id == _JOB_ID
    assert job.status == JobStatus.PENDING
    assert job.type == JobType.PARSE_DOCUMENT


# ===========================================================================
# GET /documents und GET /documents/{id}
# ===========================================================================


def test_list_documents(test_client: TestClient) -> None:
    response = test_client.get("/documents")
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert len(body["items"]) == 1


def test_get_document_by_id(test_client: TestClient) -> None:
    response = test_client.get(f"/documents/{_DOC_ID}")
    assert response.status_code == 200
    assert response.json()["id"] == str(_DOC_ID)


def test_get_document_not_found(test_client: TestClient, mock_service: DocumentService) -> None:
    mock_service._repo.get_by_id = AsyncMock(return_value=None)
    response = test_client.get(f"/documents/{uuid4()}")
    assert response.status_code == 404


# ===========================================================================
# DELETE /documents/{id}
# ===========================================================================


def test_delete_document(test_client: TestClient) -> None:
    response = test_client.delete(f"/documents/{_DOC_ID}")
    assert response.status_code == 204


def test_delete_document_not_found(test_client: TestClient, mock_service: DocumentService) -> None:
    mock_service._repo.delete = AsyncMock(return_value=False)
    response = test_client.delete(f"/documents/{uuid4()}")
    assert response.status_code == 404
