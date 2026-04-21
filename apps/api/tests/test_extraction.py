"""Tests für ExtractionService (Deal-Extraction-Pipeline).

Alle LLM-Calls werden via MagicMock/AsyncMock gemockt — keine echten API-Calls.
Alle DB-Calls werden via AsyncMock auf den Repositories gemockt.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest

from app.schemas.deal_extraction import (
    DealExtractionField,
    DealExtractionRead,
    DealExtractionStatus,
)
from app.schemas.venue import CountryCode, VenueRead
from app.services.extraction_service import (
    ExtractionAlreadyProcessedError,
    ExtractionService,
)
from app.services.llm.schemas import LlmCallResult

# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------

USER_ID = uuid4()
DOC_ID = uuid4()
VENUE_ID = uuid4()
EXTRACTION_ID = uuid4()

_NOW = datetime(2026, 4, 21, 12, 0, 0, tzinfo=timezone.utc)


def _make_llm_result(parsed_json: dict[str, Any], cost: float = 0.001) -> LlmCallResult:
    return LlmCallResult(
        model_used="anthropic/claude-sonnet-4.5",
        content=json.dumps(parsed_json),
        parsed_json=parsed_json,
        input_tokens=500,
        output_tokens=200,
        cost_usd=cost,
        latency_ms=1200,
        confidence_score=0.88,
        raw_response_id="gen-test-001",
    )


def _make_extraction_read(
    extracted_data: dict[str, DealExtractionField],
    status: DealExtractionStatus = DealExtractionStatus.PENDING_REVIEW,
    venue_id: UUID | None = VENUE_ID,
) -> DealExtractionRead:
    return DealExtractionRead(
        id=EXTRACTION_ID,
        document_id=DOC_ID,
        venue_id=venue_id,
        extracted_data=extracted_data,
        status=status,
        llm_model="anthropic/claude-sonnet-4.5",
        llm_cost_usd=0.001,
        created_at=_NOW,
    )


def _make_venue_read(name: str = "Gruenspan") -> VenueRead:
    return VenueRead(
        id=VENUE_ID,
        user_id=USER_ID,
        name=name,
        address="Grosse Freiheit 36",
        city="Hamburg",
        country=CountryCode.DE,
        created_at=_NOW,
        updated_at=_NOW,
    )


@pytest.fixture
def mock_llm() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def mock_extraction_repo() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def mock_venue_repo() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def mock_supabase() -> MagicMock:
    """Stub-Supabase-Client für record_call und audit_log."""
    client = MagicMock()
    # record_call macht synchronen .insert().execute() auf llm_calls
    insert_mock = MagicMock()
    insert_mock.execute.return_value = MagicMock(
        data=[{"id": str(uuid4())}]
    )
    client.table.return_value.insert.return_value = insert_mock
    return client


@pytest.fixture
def service(
    mock_llm: AsyncMock,
    mock_extraction_repo: AsyncMock,
    mock_venue_repo: AsyncMock,
    mock_supabase: MagicMock,
) -> ExtractionService:
    return ExtractionService(
        llm_gateway=mock_llm,
        extraction_repo=mock_extraction_repo,
        venue_repo=mock_venue_repo,
        supabase_client=mock_supabase,
    )


# ------------------------------------------------------------------
# extract_from_text
# ------------------------------------------------------------------


async def test_extract_happy_path_clear_fee(
    service: ExtractionService,
    mock_llm: AsyncMock,
    mock_extraction_repo: AsyncMock,
    mock_supabase: MagicMock,
) -> None:
    """Klarer Fee-Wert → fee_eur=500.0, confidence>0.8."""
    llm_json = {
        "fee_eur": {"value": 500.0, "confidence": 0.95, "source_snippet": "Miete: 500 EUR netto"},
        "venue_name": {"value": "Testclub", "confidence": 0.98, "source_snippet": "Testclub GmbH"},
    }
    mock_llm.complete = AsyncMock(return_value=_make_llm_result(llm_json))

    expected_extraction = _make_extraction_read(
        extracted_data={
            "fee_eur": DealExtractionField(value=500.0, confidence=0.95, source_snippet="Miete: 500 EUR netto"),
            "venue_name": DealExtractionField(value="Testclub", confidence=0.98, source_snippet="Testclub GmbH"),
        }
    )
    mock_extraction_repo.create = AsyncMock(return_value=expected_extraction)

    result = await service.extract_from_text(
        user_id=USER_ID,
        document_id=DOC_ID,
        text="Venue: Testclub GmbH. Miete: 500 EUR netto.",
        venue_id=VENUE_ID,
    )

    assert result.extracted_data["fee_eur"].value == 500.0
    assert result.extracted_data["fee_eur"].confidence > 0.8
    assert result.status == DealExtractionStatus.PENDING_REVIEW

    # LLM wurde mit DEAL_EXTRACTION TaskType aufgerufen
    mock_llm.complete.assert_awaited_once()
    call_kwargs = mock_llm.complete.call_args
    from app.services.llm.router import TaskType
    assert call_kwargs.kwargs["task_type"] == TaskType.DEAL_EXTRACTION
    assert call_kwargs.kwargs["json_schema"] is not None


async def test_extract_ambiguous_text_low_confidence(
    service: ExtractionService,
    mock_llm: AsyncMock,
    mock_extraction_repo: AsyncMock,
) -> None:
    """Mehrdeutiger Text → confidence<0.5, source_snippet trotzdem vorhanden."""
    llm_json = {
        "fee_eur": {
            "value": 300.0,
            "confidence": 0.40,
            "source_snippet": "ca. 300 oder 400 Euro je nach Auslastung",
        }
    }
    mock_llm.complete = AsyncMock(return_value=_make_llm_result(llm_json))

    expected_extraction = _make_extraction_read(
        extracted_data={
            "fee_eur": DealExtractionField(
                value=300.0,
                confidence=0.40,
                source_snippet="ca. 300 oder 400 Euro je nach Auslastung",
            )
        }
    )
    mock_extraction_repo.create = AsyncMock(return_value=expected_extraction)

    result = await service.extract_from_text(
        user_id=USER_ID, document_id=DOC_ID, text="Miete ca. 300 oder 400 Euro je nach Auslastung."
    )

    field = result.extracted_data["fee_eur"]
    assert field.confidence < 0.5
    assert field.source_snippet is not None
    assert len(field.source_snippet) > 0


async def test_extract_stores_pending_review_status(
    service: ExtractionService,
    mock_llm: AsyncMock,
    mock_extraction_repo: AsyncMock,
) -> None:
    """Extraktion wird immer mit pending_review gespeichert — niemals direkt applied."""
    mock_llm.complete = AsyncMock(
        return_value=_make_llm_result(
            {"venue_name": {"value": "Foo", "confidence": 0.9, "source_snippet": "Foo Bar"}}
        )
    )
    expected = _make_extraction_read(
        extracted_data={
            "venue_name": DealExtractionField(value="Foo", confidence=0.9, source_snippet="Foo Bar")
        },
        status=DealExtractionStatus.PENDING_REVIEW,
    )
    mock_extraction_repo.create = AsyncMock(return_value=expected)

    result = await service.extract_from_text(
        user_id=USER_ID, document_id=DOC_ID, text="Foo Bar Vertrag"
    )
    assert result.status == DealExtractionStatus.PENDING_REVIEW


# ------------------------------------------------------------------
# approve_extraction
# ------------------------------------------------------------------


async def test_approve_extraction_updates_venue(
    service: ExtractionService,
    mock_extraction_repo: AsyncMock,
    mock_venue_repo: AsyncMock,
    mock_supabase: MagicMock,
) -> None:
    """Approve → VenueRead mit aktualisierten Feldern."""
    extraction = _make_extraction_read(
        extracted_data={
            "venue_name": DealExtractionField(value="Gruenspan Updated", confidence=0.95),
            "fee_eur": DealExtractionField(value=750.0, confidence=0.92, source_snippet="Miete: 750 EUR"),
            "capacity": DealExtractionField(value=400, confidence=0.88, source_snippet="Kapazität: 400 Personen"),
        },
        status=DealExtractionStatus.PENDING_REVIEW,
        venue_id=VENUE_ID,
    )
    mock_extraction_repo.get_by_id = AsyncMock(return_value=extraction)
    mock_extraction_repo.update_status = AsyncMock(return_value=extraction)

    expected_venue = _make_venue_read(name="Gruenspan Updated")
    expected_venue = expected_venue.model_copy(update={"rent_amount": 750.0, "capacity": 400})
    mock_venue_repo.update = AsyncMock(return_value=expected_venue)

    # audit_log via supabase stub
    audit_table_mock = MagicMock()
    audit_insert_mock = MagicMock()
    audit_insert_mock.execute = AsyncMock(return_value=MagicMock(data=[{"id": str(uuid4())}]))
    audit_table_mock.insert.return_value = audit_insert_mock
    mock_supabase.table.side_effect = lambda name: audit_table_mock

    result = await service.approve_extraction(user_id=USER_ID, extraction_id=EXTRACTION_ID)

    assert result.name == "Gruenspan Updated"
    assert result.rent_amount == 750.0
    assert result.capacity == 400
    mock_venue_repo.update.assert_awaited_once()
    mock_extraction_repo.update_status.assert_awaited_once()
    _, kwargs = mock_extraction_repo.update_status.call_args
    assert kwargs["status"] == DealExtractionStatus.APPLIED
    assert kwargs["reviewed_by"] == USER_ID


async def test_approve_creates_new_venue_when_no_venue_id(
    service: ExtractionService,
    mock_extraction_repo: AsyncMock,
    mock_venue_repo: AsyncMock,
    mock_supabase: MagicMock,
) -> None:
    """Wenn venue_id=None → neues Venue wird erstellt."""
    extraction = _make_extraction_read(
        extracted_data={
            "venue_name": DealExtractionField(value="Neues Venue", confidence=0.9),
            "city": DealExtractionField(value="Berlin", confidence=0.95, source_snippet="Berlin"),
        },
        status=DealExtractionStatus.PENDING_REVIEW,
        venue_id=None,
    )
    mock_extraction_repo.get_by_id = AsyncMock(return_value=extraction)
    mock_extraction_repo.update_status = AsyncMock(return_value=extraction)

    new_venue = _make_venue_read(name="Neues Venue")
    mock_venue_repo.create = AsyncMock(return_value=new_venue)

    audit_table = MagicMock()
    audit_insert = MagicMock()
    audit_insert.execute = AsyncMock(return_value=MagicMock(data=[{}]))
    audit_table.insert.return_value = audit_insert
    mock_supabase.table.return_value = audit_table

    result = await service.approve_extraction(user_id=USER_ID, extraction_id=EXTRACTION_ID)

    mock_venue_repo.create.assert_awaited_once()
    assert result.name == "Neues Venue"


# ------------------------------------------------------------------
# reject_extraction
# ------------------------------------------------------------------


async def test_reject_extraction(
    service: ExtractionService,
    mock_extraction_repo: AsyncMock,
) -> None:
    """Reject → Status wird auf `rejected` gesetzt."""
    extraction = _make_extraction_read(
        extracted_data={
            "fee_eur": DealExtractionField(value=100.0, confidence=0.3, source_snippet="unklar")
        },
        status=DealExtractionStatus.PENDING_REVIEW,
    )
    mock_extraction_repo.get_by_id = AsyncMock(return_value=extraction)

    rejected = extraction.model_copy(update={"status": DealExtractionStatus.REJECTED})
    mock_extraction_repo.update_status = AsyncMock(return_value=rejected)

    result = await service.reject_extraction(
        user_id=USER_ID,
        extraction_id=EXTRACTION_ID,
        reason="Zahlen passen nicht zur Rechnung.",
    )

    assert result.status == DealExtractionStatus.REJECTED
    mock_extraction_repo.update_status.assert_awaited_once()
    _, kwargs = mock_extraction_repo.update_status.call_args
    assert kwargs["status"] == DealExtractionStatus.REJECTED


# ------------------------------------------------------------------
# Double-Approve Guard
# ------------------------------------------------------------------


async def test_double_approve_raises(
    service: ExtractionService,
    mock_extraction_repo: AsyncMock,
) -> None:
    """Zweites approve() auf bereits `applied`-Extraction → ExtractionAlreadyProcessedError."""
    already_applied = _make_extraction_read(
        extracted_data={},
        status=DealExtractionStatus.APPLIED,
    )
    mock_extraction_repo.get_by_id = AsyncMock(return_value=already_applied)

    with pytest.raises(ExtractionAlreadyProcessedError):
        await service.approve_extraction(user_id=USER_ID, extraction_id=EXTRACTION_ID)


async def test_approve_rejected_extraction_raises(
    service: ExtractionService,
    mock_extraction_repo: AsyncMock,
) -> None:
    """approve() auf `rejected`-Extraction → ExtractionAlreadyProcessedError."""
    rejected = _make_extraction_read(
        extracted_data={},
        status=DealExtractionStatus.REJECTED,
    )
    mock_extraction_repo.get_by_id = AsyncMock(return_value=rejected)

    with pytest.raises(ExtractionAlreadyProcessedError):
        await service.approve_extraction(user_id=USER_ID, extraction_id=EXTRACTION_ID)


async def test_reject_already_applied_raises(
    service: ExtractionService,
    mock_extraction_repo: AsyncMock,
) -> None:
    """reject() auf `applied`-Extraction → ExtractionAlreadyProcessedError."""
    applied = _make_extraction_read(
        extracted_data={},
        status=DealExtractionStatus.APPLIED,
    )
    mock_extraction_repo.get_by_id = AsyncMock(return_value=applied)

    with pytest.raises(ExtractionAlreadyProcessedError):
        await service.reject_extraction(user_id=USER_ID, extraction_id=EXTRACTION_ID)


# ------------------------------------------------------------------
# _parse_llm_output Unit-Tests
# ------------------------------------------------------------------


def test_parse_llm_output_valid() -> None:
    """Korrekt strukturiertes LLM-Output wird vollständig geparst."""
    raw = {
        "fee_eur": {"value": 500.0, "confidence": 0.95, "source_snippet": "Miete: 500 EUR"},
        "venue_name": {"value": "Testclub", "confidence": 0.99},
        "capacity": {"value": 300, "confidence": 0.87, "source_snippet": "Kapazität: 300"},
    }
    result = ExtractionService._parse_llm_output(raw)

    assert "fee_eur" in result
    assert result["fee_eur"].value == 500.0
    assert result["fee_eur"].confidence == pytest.approx(0.95)
    assert result["fee_eur"].source_snippet == "Miete: 500 EUR"
    assert result["venue_name"].source_snippet is None
    assert "capacity" in result


def test_parse_llm_output_skips_invalid_entries() -> None:
    """Felder ohne `confidence` oder mit falschen Typen werden übersprungen."""
    raw: dict[str, Any] = {
        "fee_eur": {"value": 500.0},  # fehlendes confidence
        "venue_name": "Direkter String statt Objekt",  # falscher Typ
        "capacity": {"value": 300, "confidence": 1.5},  # confidence > 1.0
        "city": {"value": "Berlin", "confidence": 0.8},  # valide
    }
    result = ExtractionService._parse_llm_output(raw)

    assert "fee_eur" not in result
    assert "venue_name" not in result
    assert "capacity" not in result
    assert "city" in result


def test_mean_confidence_empty() -> None:
    assert ExtractionService._mean_confidence({}) == 0.0


def test_mean_confidence_calculated() -> None:
    data = {
        "a": DealExtractionField(value=1, confidence=0.8),
        "b": DealExtractionField(value=2, confidence=0.6),
        "c": DealExtractionField(value=3, confidence=1.0),
    }
    result = ExtractionService._mean_confidence(data)
    assert result == pytest.approx(0.8)


# ------------------------------------------------------------------
# _map_to_venue_update
# ------------------------------------------------------------------


def test_map_to_venue_update_fee_and_curfew() -> None:
    """fee_eur → rent_amount, curfew_time HH:MM → datetime.time."""
    from datetime import time as dt_time

    data = {
        "fee_eur": DealExtractionField(value=1500.0, confidence=0.9),
        "venue_name": DealExtractionField(value="My Venue", confidence=0.95),
        "curfew_time": DealExtractionField(value="23:00", confidence=0.98),
        "capacity": DealExtractionField(value=500, confidence=0.85),
    }
    update = ExtractionService._map_to_venue_update(data)

    assert update.rent_amount == 1500.0
    assert update.name == "My Venue"
    assert update.curfew == dt_time(23, 0)
    assert update.capacity == 500
