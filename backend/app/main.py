from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException

from app.api import health, v1
from app.core.config import Settings
from app.core.errors import handle_unexpected_errors, http_error, validation_error
from app.core.logging import configure_logging
from app.core.middleware import request_context


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    app = FastAPI(title="opsPilot AI", version="0.0.0", debug=False)
    app.state.logger = configure_logging(settings.log_level)
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(RequestValidationError, validation_error)

    # Last added runs first. IDs cover preflights and CORS also applies to 500s.
    app.middleware("http")(handle_unexpected_errors)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET"],
        allow_headers=["X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.middleware("http")(request_context)

    app.include_router(health.router)
    app.include_router(v1.router)
    return app


app = create_app()
