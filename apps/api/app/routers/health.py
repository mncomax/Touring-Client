"""Health-check endpoints."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def healthcheck() -> dict[str, str]:
    return {"status": "ok", "service": "touring-client-api", "version": "0.1.0"}


@router.get("/")
async def root() -> dict[str, str]:
    return {"name": "Touring Client API", "docs": "/docs"}
