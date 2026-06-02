"""FastAPI application factory: middleware, exception handlers, routers.

This is a pure JSON API; the UI is a separate Next.js app (``frontend/``) that calls it.
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.request_id import RequestIdMiddleware
from app.routers import chat, criteria, search_configs


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    app = FastAPI(title="BlueKnight — Persistent Agent Chat")

    # CORS for the Next.js dev server. The frontend also proxies via a Next rewrite,
    # so this mainly helps when the API is called directly from a browser.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["ETag", "X-Request-ID"],
    )
    app.add_middleware(RequestIdMiddleware)
    register_exception_handlers(app)

    app.include_router(search_configs.router)
    app.include_router(chat.router)
    app.include_router(criteria.router)

    @app.get("/healthz", tags=["meta"])
    async def healthz() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
