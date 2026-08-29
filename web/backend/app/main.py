"""FastAPI application factory and entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings

OPENAPI_TAGS = [
    {
        "name": "authentication",
        "description": "Register, log in, rotate refresh tokens, and log out.",
    },
    {
        "name": "articles",
        "description": "Browse, filter, search, and read published medical articles.",
    },
    {
        "name": "favorites",
        "description": "Save or unsave published articles for the bearer-token user.",
    },
    {
        "name": "translations",
        "description": (
            "Translate published English articles to Vietnamese using the configured model."
        ),
    },
    {"name": "health", "description": "API process health information."},
]


def create_application() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        The configured FastAPI application.
    """
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        description=(
            "REST API for browsing English medical articles, translating them into Vietnamese, "
            "and managing a personal saved-article library.\n\n"
            "Use `POST /api/v1/auth/login` to obtain an access token. For protected endpoints, "
            "select **Authorize** and paste the access token into the BearerAuth field."
        ),
        debug=settings.debug,
        version="0.1.0",
        openapi_url=settings.openapi_url,
        docs_url=settings.docs_url,
        redoc_url=settings.redoc_url,
        openapi_tags=OPENAPI_TAGS,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    application.include_router(api_router, prefix=settings.api_v1_prefix)
    return application


app = create_application()
