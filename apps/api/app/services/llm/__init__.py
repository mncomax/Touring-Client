"""LLM-Gateway-Modul (OpenRouter-basiert).

Öffentliche API:
    - LlmGateway          : Hauptklasse (async complete / stream)
    - TaskType            : StrEnum aller Task-Typen
    - TASK_TO_MODEL       : Routing-Tabelle
    - LlmCallResult       : Response-Container
    - ChatMessage         : Request-Message
"""
from .gateway import LlmGateway
from .router import TASK_TO_MODEL, TaskType
from .schemas import ChatMessage, LlmCallResult

__all__ = [
    "TASK_TO_MODEL",
    "ChatMessage",
    "LlmCallResult",
    "LlmGateway",
    "TaskType",
]
