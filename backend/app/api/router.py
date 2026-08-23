"""Top-level API router composition."""

from fastapi import APIRouter

from app.modules.articles.router import router as articles_router
from app.modules.auth.router import router as auth_router
from app.modules.favorites.router import router as favorites_router
from app.modules.health.router import router as health_router
from app.modules.translations.router import router as translations_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(articles_router)
api_router.include_router(favorites_router)
api_router.include_router(translations_router)
api_router.include_router(health_router)
