"""Auth-spezifische Pydantic-Schemas.

UserContext wird von allen geschützten Routen als Dependency-Ergebnis genutzt.
TokenPayload spiegelt die relevanten Claims des Supabase-JWT wider.
"""
from uuid import UUID

from app.schemas.common import BaseSchema, UserRole


class UserContext(BaseSchema):
    """Validierter User-Kontext nach JWT-Verifizierung."""

    user_id: UUID
    email: str  # EmailStr benötigt pydantic[email] — plain str bis dep ergänzt
    role: UserRole = UserRole.USER


class TokenPayload(BaseSchema):
    """Relevante Claims aus dem Supabase JWT (HS256)."""

    sub: str
    email: str
    exp: int
    # Supabase-Role: "authenticated" für normale User, "service_role" für Admin
    role: str = "authenticated"
