"""Tests für `LlmGateway` - mockt OpenRouter via `respx`."""
from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx

from app.services.llm.exceptions import (
    BudgetExceededError,
    ModelUnavailableError,
    StructuredOutputValidationError,
)
from app.services.llm.gateway import LlmGateway
from app.services.llm.router import TaskType
from app.services.llm.schemas import ChatMessage

BASE_URL = "https://openrouter.ai/api/v1"
COMPLETIONS_URL = f"{BASE_URL}/chat/completions"


def _openrouter_response(
    content: str,
    model: str = "anthropic/claude-sonnet-4.5",
    prompt_tokens: int = 120,
    completion_tokens: int = 80,
    response_id: str = "gen-xyz-123",
) -> dict[str, Any]:
    return {
        "id": response_id,
        "model": model,
        "choices": [{"message": {"role": "assistant", "content": content}}],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
    }


@pytest.fixture
def gateway() -> LlmGateway:
    """Fast retries für Tests; Budget großzügig."""
    client = httpx.AsyncClient(base_url=BASE_URL, timeout=5.0)
    return LlmGateway(
        api_key="sk-or-test-fake",
        base_url=BASE_URL,
        monthly_budget_usd=50.0,
        http_client=client,
        max_retries=3,
        retry_min_wait_s=0.01,
        retry_max_wait_s=0.02,
    )


SIMPLE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "venue_name": {"type": "string"},
        "rent": {"type": "number"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
    "required": ["venue_name", "rent"],
}


@respx.mock
async def test_happy_path_with_schema(gateway: LlmGateway) -> None:
    valid_content = json.dumps(
        {"venue_name": "Gruenspan", "rent": 2500, "confidence": 0.95}
    )
    respx.post(COMPLETIONS_URL).mock(
        return_value=httpx.Response(200, json=_openrouter_response(valid_content))
    )

    result = await gateway.complete(
        task_type=TaskType.DEAL_EXTRACTION,
        messages=[ChatMessage(role="user", content="Extract deal")],
        json_schema=SIMPLE_SCHEMA,
    )

    assert result.model_used == "anthropic/claude-sonnet-4.5"
    assert result.parsed_json == {"venue_name": "Gruenspan", "rent": 2500, "confidence": 0.95}
    assert result.input_tokens == 120
    assert result.output_tokens == 80
    assert result.cost_usd == pytest.approx(120 / 1_000_000 * 3.0 + 80 / 1_000_000 * 15.0)
    assert result.confidence_score is not None
    assert result.confidence_score == pytest.approx(0.4 + 0.2 + 0.0 + 0.2 * 0.95)
    assert result.raw_response_id == "gen-xyz-123"

    await gateway.aclose()


@respx.mock
async def test_schema_violation_reduces_confidence(gateway: LlmGateway) -> None:
    # Fehlendes required-Feld 'rent' -> jsonschema schlägt fehl.
    invalid_content = json.dumps({"venue_name": "Gruenspan"})
    respx.post(COMPLETIONS_URL).mock(
        return_value=httpx.Response(200, json=_openrouter_response(invalid_content))
    )

    result = await gateway.complete(
        task_type=TaskType.DEAL_EXTRACTION,
        messages=[ChatMessage(role="user", content="Extract deal")],
        json_schema=SIMPLE_SCHEMA,
    )

    assert result.parsed_json == {"venue_name": "Gruenspan"}
    assert result.confidence_score is not None
    assert result.confidence_score < 1.0
    # schema_validity=0 (violates) + required=0.5 (1 of 2) + snippets=0 + self=0.5 (default)
    # 0.0*0.4 + 0.5*0.2 + 0.0*0.2 + 0.5*0.2 = 0.2
    assert result.confidence_score == pytest.approx(0.2)

    await gateway.aclose()


@respx.mock
async def test_invalid_json_raises_structured_output_error(gateway: LlmGateway) -> None:
    respx.post(COMPLETIONS_URL).mock(
        return_value=httpx.Response(200, json=_openrouter_response("not json at all"))
    )

    with pytest.raises(StructuredOutputValidationError):
        await gateway.complete(
            task_type=TaskType.DEAL_EXTRACTION,
            messages=[ChatMessage(role="user", content="x")],
            json_schema=SIMPLE_SCHEMA,
        )

    await gateway.aclose()


@respx.mock
async def test_5xx_retries_then_succeeds(gateway: LlmGateway) -> None:
    content = json.dumps({"venue_name": "Foo", "rent": 1000})
    route = respx.post(COMPLETIONS_URL).mock(
        side_effect=[
            httpx.Response(503, text="service unavailable"),
            httpx.Response(500, text="internal"),
            httpx.Response(200, json=_openrouter_response(content)),
        ]
    )

    result = await gateway.complete(
        task_type=TaskType.DEAL_EXTRACTION,
        messages=[ChatMessage(role="user", content="x")],
        json_schema=SIMPLE_SCHEMA,
    )

    assert route.call_count == 3
    assert result.parsed_json == {"venue_name": "Foo", "rent": 1000}

    await gateway.aclose()


@respx.mock
async def test_4xx_does_not_retry_and_raises_without_fallback() -> None:
    # Task ohne Fallback -> 4xx muss direkt als ModelUnavailableError propagieren.
    client = httpx.AsyncClient(base_url=BASE_URL, timeout=5.0)
    gw = LlmGateway(
        api_key="sk-or-test-fake",
        base_url=BASE_URL,
        http_client=client,
        max_retries=3,
        retry_min_wait_s=0.01,
        retry_max_wait_s=0.02,
    )
    route = respx.post(COMPLETIONS_URL).mock(
        return_value=httpx.Response(400, text="bad request")
    )

    with pytest.raises(ModelUnavailableError):
        await gw.complete(
            task_type=TaskType.ALERT_REASONING,  # kein fallback definiert
            messages=[ChatMessage(role="user", content="x")],
        )

    assert route.call_count == 1  # Kein Retry, kein Fallback

    await gw.aclose()


@respx.mock
async def test_fallback_kicks_in_when_primary_fails(gateway: LlmGateway) -> None:
    # DEAL_EXTRACTION: primary=Sonnet, fallback=Gemini Pro.
    # Primary 4xx -> kein retry, dann Fallback ein Versuch.
    content = json.dumps({"venue_name": "X", "rent": 100})

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if body["model"] == "anthropic/claude-sonnet-4.5":
            return httpx.Response(400, text="bad")
        return httpx.Response(
            200, json=_openrouter_response(content, model="google/gemini-2.5-pro")
        )

    respx.post(COMPLETIONS_URL).mock(side_effect=handler)

    result = await gateway.complete(
        task_type=TaskType.DEAL_EXTRACTION,
        messages=[ChatMessage(role="user", content="x")],
        json_schema=SIMPLE_SCHEMA,
    )

    assert result.model_used == "google/gemini-2.5-pro"
    await gateway.aclose()


@respx.mock
async def test_budget_exceeded_raises_before_call(gateway: LlmGateway) -> None:
    # Mock wäre nicht nötig, aber wir verifizieren, dass KEIN Request rausgeht.
    route = respx.post(COMPLETIONS_URL).mock(
        return_value=httpx.Response(200, json=_openrouter_response("{}"))
    )

    with pytest.raises(BudgetExceededError):
        await gateway.complete(
            task_type=TaskType.CHAT_QUERY,
            messages=[ChatMessage(role="user", content="hello")],
            current_spend_usd=51.0,  # over budget (50.0)
        )

    assert route.call_count == 0
    await gateway.aclose()


def test_check_budget_boundary() -> None:
    gw = LlmGateway(api_key="x", monthly_budget_usd=10.0)
    assert gw.check_budget(0.0) is True
    assert gw.check_budget(9.99) is True
    assert gw.check_budget(10.0) is False
    assert gw.check_budget(11.0) is False


async def test_stream_not_implemented() -> None:
    gw = LlmGateway(api_key="x")
    with pytest.raises(NotImplementedError):
        await gw.stream(
            task_type=TaskType.CHAT_QUERY,
            messages=[ChatMessage(role="user", content="hi")],
        )
