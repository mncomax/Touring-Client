"""Tests für das Task-zu-Modell-Routing."""
from __future__ import annotations

from app.services.llm.router import TASK_TO_MODEL, TaskType, get_route


def test_all_task_types_have_a_route() -> None:
    for task in TaskType:
        assert task in TASK_TO_MODEL, f"No route for {task}"
        route = TASK_TO_MODEL[task]
        assert "primary" in route
        assert route["primary"]  # nicht leer


def test_tier1_tasks_have_no_fallback() -> None:
    # Gemäß LLM_STRATEGY.md: Tier 1 (kritisch) kein Downgrade-Fallback.
    assert "fallback" not in TASK_TO_MODEL[TaskType.ALERT_REASONING]
    assert "fallback" not in TASK_TO_MODEL[TaskType.EVENT_NORMALIZE]
    assert "fallback" not in TASK_TO_MODEL[TaskType.BULK_SUMMARIZE]
    assert "fallback" not in TASK_TO_MODEL[TaskType.OCR_ASSIST]


def test_deal_extraction_uses_sonnet_with_gemini_fallback() -> None:
    route = get_route(TaskType.DEAL_EXTRACTION)
    assert route["primary"] == "anthropic/claude-sonnet-4.5"
    assert route.get("fallback") == "google/gemini-2.5-pro"


def test_chat_query_uses_haiku_with_flash_fallback() -> None:
    route = get_route(TaskType.CHAT_QUERY)
    assert route["primary"] == "anthropic/claude-haiku-4.5"
    assert route.get("fallback") == "google/gemini-2.5-flash"


def test_task_type_is_str_enum() -> None:
    # Erlaubt sauberes JSON-Logging via task_type.value
    assert TaskType.CHAT_QUERY == "chat_query"
    assert str(TaskType.CHAT_QUERY.value) == "chat_query"
