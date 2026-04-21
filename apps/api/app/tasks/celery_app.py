"""Celery-Applikation — einzige Instanz (Singleton via Modul-Scope).

Broker und Backend werden aus Settings geladen.
Verbindung wird erst beim ersten Task-Dispatch aufgebaut (lazy).
"""
from __future__ import annotations

from celery import Celery  # type: ignore[import-untyped]

from app.config import get_settings

_settings = get_settings()

celery_app = Celery(
    "touring_client",
    broker=_settings.redis_url,
    backend=_settings.redis_url,
    include=["app.tasks.document_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Europe/Berlin",
    enable_utc=True,
    task_track_started=True,
    # Worker wartet maximal 10 Minuten auf ein Task-Result
    result_expires=600,
)
