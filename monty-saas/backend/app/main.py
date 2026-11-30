from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.v1.router import router as v1_router
from app.core.config import load_settings
from app.core.http_hardening import SecurityHeadersMiddleware
from app.core.observability import StructuredObservabilityMiddleware, configure_json_logging, init_sentry
from app.db.runtime_guard import verify_runtime_role
from app.db.session import verify_database_connectivity


def create_app() -> FastAPI:
    settings = load_settings()
    logger = configure_json_logging()
    init_sentry(settings)

    # Fail-fast synchrone : aucune production ne démarre sans PostgreSQL configuré.
    settings.assert_production_ready()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if settings.is_production:
            await verify_database_connectivity(settings)
            if not settings.storage_persistent:
                logger.warning(
                    "storage_non_persistent",
                    extra={
                        "extra_fields": {
                            "event": "storage_non_persistent",
                            "storage_backend": settings.storage_backend_configured,
                            "hint": "Configurer SUPABASE_URL/S3 ou STORAGE_LOCAL_ROOT vers un volume persistant.",
                        }
                    },
                )
        report = await verify_runtime_role(settings)
        logger.info("db_runtime_role_checked", extra={"db_role": report})
        yield

    app = FastAPI(
        title="Monty SaaS Immobilier API",
        version="2.0.0",
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        lifespan=lifespan,
    )
    app.add_middleware(SecurityHeadersMiddleware,
        is_production=settings.is_production,
        trust_proxy_headers=settings.trust_proxy_headers,
    )
    app.add_middleware(StructuredObservabilityMiddleware, logger=logger)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )
    if settings.allowed_hosts:
        # Ajouté en dernier : rejette un Host étranger avant tout autre traitement.
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(settings.allowed_hosts))
    elif settings.is_production:
        logger.warning("http.allowed_hosts_absent", extra={"extra_fields": {"impact": "Host non filtré"}})
    app.include_router(v1_router)
    return app


app = create_app()


if __name__ == "__main__":
    import os
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=True)
