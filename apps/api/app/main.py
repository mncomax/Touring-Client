"""FastAPI application entrypoint."""
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.auth.middleware import AuthMiddleware
from app.config import get_settings
from app.routers import health
from app.routers import deal_extractions, jobs
from app.routers import documents, external_events, venues, shows, tours, users
from app.routers import weather


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Touring Client API",
        version="0.1.0",
        description="KI-gestützte Tour-Planungs-API",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(AuthMiddleware)

    app.include_router(health.router, tags=["health"])
    app.include_router(users.router, prefix="/api")
    app.include_router(tours.router)
    app.include_router(shows.router)
    app.include_router(venues.router)
    app.include_router(external_events.router)
    app.include_router(documents.router)
    app.include_router(deal_extractions.router)
    app.include_router(jobs.router)
    app.include_router(weather.router)
    return app


app = create_app()
