"""Hauptklasse `LlmGateway` — einziger Einstiegspunkt ins LLM-Subsystem.

Verantwortlichkeiten:
- Modell-Routing via `router.TASK_TO_MODEL`
- HTTP-Call gegen OpenRouter (OpenAI-kompatibel) via httpx.AsyncClient
- Retry (tenacity): 3x exponential backoff, NUR bei 5xx + ConnectError
- Fallback-Modell: 1x Versuch, wenn Primary endgültig fehlschlägt
- Cost-Berechnung (cost.py)
- Confidence-Score (confidence.py) wenn JSON-Schema übergeben wurde
- Strukturiertes Logging (structlog) - niemals Raw-Prompt, nur Hash + Token-Counts
- Budget-Guard (raises BudgetExceededError vor dem Call)
"""
from __future__ import annotations

import hashlib
import json
import time
from collections.abc import AsyncIterator
from typing import Any, Final

import httpx
import structlog
from jsonschema import ValidationError as JsonSchemaValidationError
from jsonschema import validate as jsonschema_validate
from tenacity import (
    AsyncRetrying,
    RetryError,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .confidence import compute_confidence
from .cost import MODEL_PRICING, calc_cost
from .exceptions import (
    BudgetExceededError,
    LlmError,
    ModelUnavailableError,
    StructuredOutputValidationError,
)
from .router import TASK_TO_MODEL, TaskType
from .schemas import ChatMessage, ConfidenceFactors, LlmCallResult

_logger = structlog.get_logger(__name__)

REQUEST_TIMEOUT_S: Final[float] = 60.0
MAX_RETRIES: Final[int] = 3
RETRY_MIN_WAIT_S: Final[float] = 2.0
RETRY_MAX_WAIT_S: Final[float] = 10.0


class _RetryableHttpError(Exception):
    """Internal: 5xx oder Connect-Error -> tenacity retry."""


class _NonRetryableHttpError(Exception):
    """Internal: 4xx -> kein retry, direkt weiterreichen."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        super().__init__(f"HTTP {status_code}: {message}")


def _hash_messages(messages: list[ChatMessage]) -> str:
    """SHA-256-Hash über alle Messages (für PII-sicheres Logging)."""
    payload = json.dumps(
        [{"role": m.role, "content": m.content} for m in messages],
        ensure_ascii=False,
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


class LlmGateway:
    """Async-Gateway für alle LLM-Calls via OpenRouter."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://openrouter.ai/api/v1",
        monthly_budget_usd: float = 50.0,
        http_client: httpx.AsyncClient | None = None,
        *,
        max_retries: int = MAX_RETRIES,
        retry_min_wait_s: float = RETRY_MIN_WAIT_S,
        retry_max_wait_s: float = RETRY_MAX_WAIT_S,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._monthly_budget_usd = monthly_budget_usd
        self._max_retries = max_retries
        self._retry_min_wait_s = retry_min_wait_s
        self._retry_max_wait_s = retry_max_wait_s
        # External client injection erlaubt saubere Tests (respx) + Connection-Pooling.
        self._http_client = http_client or httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT_S,
            headers={
                "HTTP-Referer": "https://touring-client.app",
                "X-Title": "Touring Client",
            },
        )
        self._owns_client = http_client is None

    async def aclose(self) -> None:
        if self._owns_client:
            await self._http_client.aclose()

    def check_budget(self, monthly_spend_usd: float) -> bool:
        """True wenn aktuelles Monats-Spending noch unter dem Budget liegt."""
        return monthly_spend_usd < self._monthly_budget_usd

    async def complete(
        self,
        task_type: TaskType,
        messages: list[ChatMessage],
        json_schema: dict[str, Any] | None = None,
        *,
        max_tokens: int = 4096,
        temperature: float = 0.1,
        current_spend_usd: float | None = None,
    ) -> LlmCallResult:
        """Führt einen LLM-Call aus und liefert ein vollständiges `LlmCallResult`."""
        if current_spend_usd is not None and not self.check_budget(current_spend_usd):
            raise BudgetExceededError(current_spend_usd, self._monthly_budget_usd)

        route = TASK_TO_MODEL[task_type]
        primary = route["primary"]
        fallback = route.get("fallback")

        prompt_hash = _hash_messages(messages)
        _logger.info(
            "llm.call.start",
            task_type=task_type.value,
            primary_model=primary,
            fallback_model=fallback,
            prompt_hash=prompt_hash,
            message_count=len(messages),
            has_schema=json_schema is not None,
        )

        try:
            return await self._call_with_retry(
                model=primary,
                messages=messages,
                json_schema=json_schema,
                max_tokens=max_tokens,
                temperature=temperature,
                prompt_hash=prompt_hash,
                task_type=task_type,
            )
        except (_NonRetryableHttpError, RetryError, _RetryableHttpError) as primary_err:
            if fallback is None:
                raise self._to_public_error(primary, primary_err) from primary_err

            _logger.warning(
                "llm.call.primary_failed_try_fallback",
                task_type=task_type.value,
                primary_model=primary,
                fallback_model=fallback,
                prompt_hash=prompt_hash,
                reason=str(primary_err),
            )
            try:
                return await self._call_once(
                    model=fallback,
                    messages=messages,
                    json_schema=json_schema,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    prompt_hash=prompt_hash,
                    task_type=task_type,
                )
            except (_NonRetryableHttpError, _RetryableHttpError) as fallback_err:
                raise self._to_public_error(fallback, fallback_err) from fallback_err

    async def stream(
        self,
        task_type: TaskType,
        messages: list[ChatMessage],
        **_kwargs: Any,
    ) -> AsyncIterator[str]:
        """Streaming-Variante — wird erst in Wave 3 benötigt (Chat-Typing-Effekt)."""
        raise NotImplementedError("Streaming wird in Wave 3 implementiert.")

    async def _call_with_retry(
        self,
        *,
        model: str,
        messages: list[ChatMessage],
        json_schema: dict[str, Any] | None,
        max_tokens: int,
        temperature: float,
        prompt_hash: str,
        task_type: TaskType,
    ) -> LlmCallResult:
        """Tenacity-Retry-Wrapper um `_call_once` (NUR für 5xx / ConnectError)."""
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(self._max_retries),
            wait=wait_exponential(
                multiplier=1, min=self._retry_min_wait_s, max=self._retry_max_wait_s
            ),
            retry=retry_if_exception_type(_RetryableHttpError),
            reraise=True,
        ):
            with attempt:
                return await self._call_once(
                    model=model,
                    messages=messages,
                    json_schema=json_schema,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    prompt_hash=prompt_hash,
                    task_type=task_type,
                )
        # Unreachable (reraise=True), aber mypy-freundlich:
        raise LlmError("Retry loop ended without result.")

    async def _call_once(
        self,
        *,
        model: str,
        messages: list[ChatMessage],
        json_schema: dict[str, Any] | None,
        max_tokens: int,
        temperature: float,
        prompt_hash: str,
        task_type: TaskType,
    ) -> LlmCallResult:
        """Ein einzelner HTTP-Call (keine Retry-Logik)."""
        body: dict[str, Any] = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if json_schema is not None:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "structured_response",
                    "strict": True,
                    "schema": json_schema,
                },
            }

        url = f"{self._base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        start = time.perf_counter()
        try:
            response = await self._http_client.post(url, json=body, headers=headers)
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout) as exc:
            raise _RetryableHttpError(f"Connection error: {exc}") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)

        if response.status_code >= 500:
            raise _RetryableHttpError(
                f"Server error {response.status_code}: {response.text[:200]}"
            )
        if response.status_code >= 400:
            raise _NonRetryableHttpError(response.status_code, response.text[:200])

        data = response.json()
        return self._parse_response(
            data=data,
            model_requested=model,
            json_schema=json_schema,
            latency_ms=latency_ms,
            prompt_hash=prompt_hash,
            task_type=task_type,
        )

    def _parse_response(
        self,
        *,
        data: dict[str, Any],
        model_requested: str,
        json_schema: dict[str, Any] | None,
        latency_ms: int,
        prompt_hash: str,
        task_type: TaskType,
    ) -> LlmCallResult:
        """Extrahiert content/usage/id aus OpenRouter-Response + berechnet cost/confidence."""
        try:
            choice = data["choices"][0]
            content: str = choice["message"]["content"] or ""
            usage = data.get("usage", {})
            input_tokens = int(usage.get("prompt_tokens", 0))
            output_tokens = int(usage.get("completion_tokens", 0))
            # OpenRouter kann ein abweichendes Modell verwenden (transparent-Fallback).
            model_used: str = data.get("model") or model_requested
            response_id: str = data.get("id", "unknown")
        except (KeyError, IndexError, TypeError) as exc:
            raise LlmError(f"Malformed OpenRouter response: {exc}") from exc

        cost_usd = calc_cost(model_used, input_tokens, output_tokens)
        if model_used not in MODEL_PRICING:
            _logger.warning(
                "llm.cost.unknown_model",
                model_used=model_used,
                model_requested=model_requested,
            )

        parsed_json: dict[str, Any] | None = None
        confidence_score: float | None = None

        if json_schema is not None:
            parsed_json, confidence_score = self._validate_and_score(
                content=content, json_schema=json_schema
            )

        _logger.info(
            "llm.call.success",
            task_type=task_type.value,
            model_requested=model_requested,
            model_used=model_used,
            prompt_hash=prompt_hash,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=round(cost_usd, 6),
            latency_ms=latency_ms,
            confidence_score=confidence_score,
        )

        return LlmCallResult(
            model_used=model_used,
            content=content,
            parsed_json=parsed_json,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost_usd,
            latency_ms=latency_ms,
            confidence_score=confidence_score,
            raw_response_id=response_id,
        )

    def _validate_and_score(
        self, *, content: str, json_schema: dict[str, Any]
    ) -> tuple[dict[str, Any] | None, float]:
        """Parsed JSON-Content, validiert gegen Schema und liefert Confidence-Score zurück."""
        parsed: dict[str, Any] | None = None
        schema_valid = 0.0
        required_fields_ratio = 0.0
        snippets_provided = 0.0
        model_self_conf = 0.5  # default wenn Modell keine Selbstangabe macht

        try:
            parsed_any = json.loads(content)
            if isinstance(parsed_any, dict):
                parsed = parsed_any
        except json.JSONDecodeError:
            parsed = None

        if parsed is not None:
            try:
                jsonschema_validate(instance=parsed, schema=json_schema)
                schema_valid = 1.0
            except JsonSchemaValidationError:
                schema_valid = 0.0

            required = json_schema.get("required", []) if isinstance(json_schema, dict) else []
            if isinstance(required, list) and required:
                present = sum(1 for key in required if key in parsed)
                required_fields_ratio = present / len(required)
            else:
                required_fields_ratio = 1.0

            if "source_snippets" in parsed or "source_snippet" in parsed:
                snippets_provided = 1.0

            raw_self = parsed.get("confidence")
            if isinstance(raw_self, (int, float)) and 0.0 <= float(raw_self) <= 1.0:
                model_self_conf = float(raw_self)

        factors = ConfidenceFactors(
            schema_validity_pass=schema_valid,
            all_required_fields=required_fields_ratio,
            source_snippets_provided=snippets_provided,
            model_self_confidence=model_self_conf,
        )
        score = compute_confidence(factors)

        if parsed is None:
            # JSON war ungültig - wir melden das als StructuredOutputValidationError.
            raise StructuredOutputValidationError(
                "LLM-Response ist kein valides JSON.", raw_content=content
            )

        return parsed, score

    @staticmethod
    def _to_public_error(model: str, exc: BaseException) -> LlmError:
        """Wandelt interne Retry-/HTTP-Exceptions in public `LlmError`-Subclasses um."""
        if isinstance(exc, _NonRetryableHttpError):
            return ModelUnavailableError(model, f"HTTP {exc.status_code}")
        if isinstance(exc, RetryError):
            inner = exc.last_attempt.exception() if exc.last_attempt else None
            return ModelUnavailableError(model, f"Retries exhausted: {inner}")
        return ModelUnavailableError(model, str(exc))


__all__ = ["LlmGateway"]
