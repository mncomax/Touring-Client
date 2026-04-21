"""Documents-Router — Upload, Listing, Text-Extraktion."""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, Form, HTTPException, Query, UploadFile, status
from supabase import Client

from app.auth.dependencies import get_current_user
from app.auth.schemas import UserContext
from app.dependencies import get_supabase_client
from app.repositories.document_repository import DocumentRepository
from app.schemas.common import Pagination
from app.schemas.document import DocumentPage, DocumentRead, DocumentType, RelatedEntityType
from app.schemas.job import JobAccepted, JobAcceptedStatus
from app.services.document_service import DocumentService
from app.services.exceptions import (
    FileTooLargeError,
    StorageError,
    UnsupportedMimeTypeError,
)

router = APIRouter(prefix="/documents", tags=["documents"])
_logger = structlog.get_logger(__name__)

# ---------------------------------------------------------------------------
# Dependency-Builder
# ---------------------------------------------------------------------------


def _build_service(
    client: Annotated[Client, Depends(get_supabase_client)],
) -> DocumentService:
    return DocumentService(DocumentRepository(client))  # type: ignore[arg-type]


_ServiceDep = Annotated[DocumentService, Depends(_build_service)]
_UserDep = Annotated[UserContext, Depends(get_current_user)]

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/upload",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Dokument hochladen",
)
async def upload_document(
    svc: _ServiceDep,
    user: _UserDep,
    file: UploadFile,
    venue_id: UUID | None = Query(default=None),
    document_type: DocumentType = Form(default=DocumentType.OTHER),
    related_entity_type: RelatedEntityType | None = Form(default=None),
    related_entity_id: UUID | None = Form(default=None),
) -> DocumentRead:
    try:
        return await svc.upload_document(
            user_id=user.user_id,
            file=file,
            venue_id=venue_id,
            document_type=document_type,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
        )
    except UnsupportedMimeTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except FileTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except StorageError as exc:
        _logger.error("document.upload.storage_error", reason=str(exc))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Storage-Upload fehlgeschlagen. Bitte erneut versuchen.",
        ) from exc


@router.get(
    "",
    response_model=DocumentPage,
    summary="Dokumente auflisten",
)
async def list_documents(
    svc: _ServiceDep,
    user: _UserDep,
    venue_id: UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
) -> DocumentPage:
    docs = await svc._repo.list_documents(user.user_id, venue_id=venue_id)
    paginated = docs[(page - 1) * page_size : page * page_size]
    return DocumentPage(
        items=paginated,
        pagination=Pagination(page=page, page_size=page_size, total=len(docs)),
    )


@router.get(
    "/{doc_id}",
    response_model=DocumentRead,
    summary="Einzelnes Dokument abrufen",
)
async def get_document(
    doc_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> DocumentRead:
    doc = await svc._repo.get_by_id(user.user_id, doc_id)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dokument '{doc_id}' nicht gefunden.",
        )
    return doc


@router.post(
    "/{doc_id}/extract",
    response_model=JobAccepted,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Text-Extraktion auslösen",
)
async def trigger_extraction(
    doc_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> JobAccepted:
    doc = await svc._repo.get_by_id(user.user_id, doc_id)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dokument '{doc_id}' nicht gefunden.",
        )
    job = await svc.trigger_extraction_job(user.user_id, doc_id)
    return JobAccepted(job_id=job.id, status=JobAcceptedStatus.PENDING)


@router.delete(
    "/{doc_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Dokument löschen",
)
async def delete_document(
    doc_id: UUID,
    svc: _ServiceDep,
    user: _UserDep,
) -> None:
    try:
        deleted = await svc._repo.delete(user.user_id, doc_id)
    except StorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Storage-Löschung fehlgeschlagen.",
        ) from exc
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dokument '{doc_id}' nicht gefunden.",
        )
