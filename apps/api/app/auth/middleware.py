"""Auth-Middleware — setzt X-User-Id Header für Logging auf /api/-Routen.

Die eigentliche Auth-Enforcement erfolgt via get_current_user-Dependency.
Diese Middleware dient ausschließlich der Nachvollziehbarkeit in Logs.
"""
from collections.abc import Awaitable, Callable

from jose import JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.config import get_settings

RequestResponseEndpoint = Callable[[Request], Awaitable[Response]]


class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        settings = get_settings()
        auth_header = request.headers.get("Authorization", "")

        if (
            request.url.path.startswith("/api/")
            and auth_header.startswith("Bearer ")
            and settings.supabase_jwt_secret
        ):
            token = auth_header.removeprefix("Bearer ")
            try:
                payload = jwt.decode(
                    token,
                    settings.supabase_jwt_secret,
                    algorithms=["HS256"],
                    options={"verify_aud": False},
                )
                user_id: str = payload.get("sub", "")
                if user_id:
                    # Inject X-User-Id in den Request-Scope für Structured-Logging
                    headers = [(k, v) for k, v in request.scope["headers"] if k != b"x-user-id"]
                    headers.append((b"x-user-id", user_id.encode()))
                    request.scope["headers"] = headers
            except JWTError:
                pass  # Ungültige Tokens werden von der Route-Dependency abgelehnt

        return await call_next(request)
