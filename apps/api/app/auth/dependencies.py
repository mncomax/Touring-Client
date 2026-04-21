"""FastAPI-Dependencies für Auth.

Primär: JWT-Decode via python-jose (HS256, SUPABASE_JWT_SECRET).
Fallback: Supabase REST GET /auth/v1/user für Tokens, die lokal nicht
verifizierbar sind (z.B. rotierte Secrets während Entwicklung).
"""
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import ExpiredSignatureError, JWTError, jwt

from app.auth.schemas import UserContext
from app.config import get_settings
from app.schemas.common import UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=True)

_CREDENTIALS_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Ungültiges Authentifizierungstoken",
    headers={"WWW-Authenticate": "Bearer"},
)

_EXPIRED_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Token abgelaufen",
    headers={"WWW-Authenticate": "Bearer"},
)


def _map_supabase_role(supabase_role: str) -> UserRole:
    """Mappt Supabase-interne Rollen auf App-Rollen."""
    if supabase_role == "service_role":
        return UserRole.ADMIN
    return UserRole.USER


async def _fallback_verify(token: str) -> UserContext:
    """Verifiziert Token via Supabase REST API (nur wenn lokale Verifikation fehlschlägt)."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise _CREDENTIALS_EXCEPTION
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{settings.supabase_url}/auth/v1/user",
                headers={
                    "Authorization": f"Bearer {token}",
                    "apikey": settings.supabase_anon_key,
                },
            )
        if resp.status_code != 200:
            raise _CREDENTIALS_EXCEPTION
        data = resp.json()
        return UserContext(
            user_id=UUID(data["id"]),
            email=data.get("email", ""),
            role=_map_supabase_role(data.get("role", "authenticated")),
        )
    except (httpx.HTTPError, KeyError, ValueError):
        raise _CREDENTIALS_EXCEPTION


async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserContext:
    """Extrahiert und validiert den User-Kontext aus dem Bearer-Token.

    Wirft HTTP 401 bei fehlendem, ungültigem oder abgelaufenem Token.
    """
    settings = get_settings()

    if not settings.supabase_jwt_secret:
        # Kein Secret konfiguriert → direkt Fallback
        return await _fallback_verify(token)

    try:
        payload = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            # Supabase nutzt "authenticated" als Audience — wir prüfen nur Signatur + Expiry
            options={"verify_aud": False},
        )
        sub: str | None = payload.get("sub")
        if not sub:
            raise _CREDENTIALS_EXCEPTION

        return UserContext(
            user_id=UUID(sub),
            email=payload.get("email", ""),
            role=_map_supabase_role(payload.get("role", "authenticated")),
        )

    except ExpiredSignatureError:
        raise _EXPIRED_EXCEPTION
    except JWTError:
        # Lokale Verifikation fehlgeschlagen → Supabase REST als Fallback
        return await _fallback_verify(token)
