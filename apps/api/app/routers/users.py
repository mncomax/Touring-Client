"""Users-Router — /api/me Endpunkte für eigenes Profil."""
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends
from pydantic import Field
from supabase import AsyncClient, create_async_client

from app.auth.dependencies import get_current_user
from app.auth.schemas import UserContext
from app.config import get_settings
from app.repositories.user_repository import UserRepository
from app.schemas.common import BaseSchema, UserProfile

router = APIRouter(prefix="/me", tags=["users"])


class UpdateMeRequest(BaseSchema):
    """Felder, die der eingeloggte User an sich selbst aktualisieren darf."""

    full_name: str | None = Field(default=None, max_length=120)
    locale: str | None = Field(default=None, pattern=r"^[a-z]{2}(-[A-Z]{2})?$")


async def _get_user_repo() -> AsyncGenerator[UserRepository, None]:
    settings = get_settings()
    client: AsyncClient = await create_async_client(
        settings.supabase_url or "http://localhost",
        settings.supabase_service_role_key or "placeholder",
    )
    yield UserRepository(client)


@router.get("", response_model=UserProfile, summary="Eigenes Profil abrufen")
async def get_me(
    current_user: UserContext = Depends(get_current_user),
    repo: UserRepository = Depends(_get_user_repo),
) -> UserProfile:
    return await repo.get_or_create(current_user.user_id, current_user.email)


@router.patch("", response_model=UserProfile, summary="Eigenes Profil aktualisieren")
async def update_me(
    data: UpdateMeRequest,
    current_user: UserContext = Depends(get_current_user),
    repo: UserRepository = Depends(_get_user_repo),
) -> UserProfile:
    update_data: dict[str, object] = {
        k: v for k, v in data.model_dump().items() if v is not None
    }
    if not update_data:
        return await repo.get_or_create(current_user.user_id, current_user.email)
    return await repo.update_profile(current_user.user_id, update_data)
