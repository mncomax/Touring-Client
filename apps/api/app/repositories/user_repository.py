"""User-Repository — Zugriff auf Supabase Auth-User-Daten.

Nutzt die Supabase Admin-Auth-API (Service-Role-Key erforderlich).
Tier und erweiterte Profilfelder werden aus user_metadata gelesen/geschrieben.
"""
from datetime import datetime
from uuid import UUID

from app.repositories.base import BaseRepository
from app.schemas.common import UserProfile, UserRole, UserTier


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _build_profile(user: object) -> UserProfile:
    """Baut ein UserProfile-Schema aus einem Supabase-User-Objekt."""
    uid: str = getattr(user, "id", "")
    email: str = getattr(user, "email", "") or ""
    created_at_raw: str | None = getattr(user, "created_at", None)
    user_metadata: dict[str, object] = getattr(user, "user_metadata", {}) or {}

    raw_role = user_metadata.get("app_role", "user")
    raw_tier = user_metadata.get("tier", "solo")

    try:
        role = UserRole(str(raw_role))
    except ValueError:
        role = UserRole.USER

    try:
        tier = UserTier(str(raw_tier))
    except ValueError:
        tier = UserTier.SOLO

    return UserProfile(
        id=UUID(uid),
        email=email,
        role=role,
        tier=tier,
        created_at=_parse_datetime(str(created_at_raw) if created_at_raw else None),
    )


class UserRepository(BaseRepository):
    async def get_by_id(self, user_id: UUID) -> UserProfile | None:
        try:
            result = await self._client.auth.admin.get_user_by_id(str(user_id))
            if result.user is None:
                return None
            return _build_profile(result.user)
        except Exception:
            return None

    async def update_profile(self, user_id: UUID, data: dict[str, object]) -> UserProfile:
        """Aktualisiert user_metadata (z.B. full_name, locale) via Admin-API."""
        result = await self._client.auth.admin.update_user_by_id(
            str(user_id),
            {"user_metadata": data},
        )
        return _build_profile(result.user)

    async def get_or_create(self, user_id: UUID, email: str) -> UserProfile:
        """Gibt das Profil zurück; fällt bei fehlendem Supabase-Eintrag auf Minimal-Profil zurück."""
        profile = await self.get_by_id(user_id)
        if profile is not None:
            return profile
        # Fallback: minimales Profil aus JWT-Claims (kein DB-Write nötig)
        return UserProfile(id=user_id, email=email)
