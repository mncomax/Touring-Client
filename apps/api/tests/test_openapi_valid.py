"""Validate `apps/api/openapi.yaml` against the OpenAPI 3.1 spec.

Rennt schnell (keine Netzwerk-Calls) und wird in CI als erster Smoke-Test
für Spec-Änderungen gemacht.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from openapi_spec_validator import validate
from openapi_spec_validator.readers import read_from_filename

SPEC_PATH = Path(__file__).resolve().parents[1] / "openapi.yaml"


def test_openapi_file_exists() -> None:
    assert SPEC_PATH.is_file(), f"OpenAPI-Spec nicht gefunden: {SPEC_PATH}"


def test_openapi_is_valid_yaml() -> None:
    with SPEC_PATH.open("r", encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    assert isinstance(doc, dict)
    assert doc.get("openapi", "").startswith("3.1"), "Erwartet OpenAPI 3.1.x"
    assert "info" in doc
    assert "paths" in doc
    assert "components" in doc


def test_openapi_spec_validates() -> None:
    spec_dict, _ = read_from_filename(str(SPEC_PATH))
    validate(spec_dict)


@pytest.mark.parametrize(
    "required_path",
    [
        "/health",
        "/me",
        "/tours",
        "/tours/{tour_id}",
        "/venues",
        "/venues/{venue_id}",
        "/venues/import",
        "/shows",
        "/shows/{show_id}",
        "/external-events",
        "/external-events/{event_id}",
        "/documents/upload",
        "/documents",
        "/documents/{document_id}",
        "/documents/{document_id}/extract",
        "/deal-extractions",
        "/deal-extractions/{extraction_id}",
        "/deal-extractions/{extraction_id}/approve",
        "/deal-extractions/{extraction_id}/reject",
        "/proposed-changes",
        "/proposed-changes/{change_id}/approve",
        "/proposed-changes/{change_id}/reject",
        "/alerts",
        "/alerts/{alert_id}/acknowledge",
        "/alerts/{alert_id}/resolve",
        "/jobs/solver/{tour_id}",
        "/jobs/{job_id}",
        "/llm/chat",
        "/routing/matrix",
        "/routing/route",
    ],
)
def test_required_paths_present(required_path: str) -> None:
    with SPEC_PATH.open("r", encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    assert required_path in doc["paths"], (
        f"Pfad fehlt in openapi.yaml: {required_path}"
    )


@pytest.mark.parametrize(
    "schema_name",
    [
        "Tour",
        "TourCreate",
        "TourUpdate",
        "TourSummary",
        "Venue",
        "VenueCreate",
        "VenueUpdate",
        "VenueImportRow",
        "Show",
        "ShowCreate",
        "ShowUpdate",
        "ExternalEvent",
        "ExternalEventCreate",
        "Document",
        "DocumentUpload",
        "DealExtraction",
        "DealExtractionField",
        "ProposedChange",
        "ProposedChangeAction",
        "Alert",
        "AlertSeverity",
        "Job",
        "JobStatus",
        "LlmChatRequest",
        "LlmChatResponse",
        "RoutingMatrixRequest",
        "RoutingMatrixResponse",
        "RoutingRouteRequest",
        "RoutingRouteResponse",
        "Error",
    ],
)
def test_required_schemas_present(schema_name: str) -> None:
    with SPEC_PATH.open("r", encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    schemas = doc["components"]["schemas"]
    assert schema_name in schemas, f"Schema fehlt: {schema_name}"


def test_security_scheme_configured() -> None:
    with SPEC_PATH.open("r", encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    schemes = doc["components"]["securitySchemes"]
    assert "bearerAuth" in schemes
    assert schemes["bearerAuth"]["type"] == "http"
    assert schemes["bearerAuth"]["scheme"] == "bearer"
    assert schemes["bearerAuth"]["bearerFormat"] == "JWT"


def test_health_endpoint_has_no_auth() -> None:
    with SPEC_PATH.open("r", encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    health_op = doc["paths"]["/health"]["get"]
    assert health_op.get("security") == [], (
        "/health sollte ohne Auth erreichbar sein (security: [])"
    )
