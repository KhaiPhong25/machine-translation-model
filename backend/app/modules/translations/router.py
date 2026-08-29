"""HTTP routes for authenticated article translation."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.modules.articles.exceptions import ArticleNotFoundError
from app.modules.auth.dependencies import get_authenticated_user
from app.modules.auth.models import User
from app.modules.translations.dependencies import (
    get_translation_pdf_renderer,
    get_translation_service,
)
from app.modules.translations.exceptions import (
    TranslationInputError,
    TranslationModelUnavailableError,
    TranslationNotFoundError,
)
from app.modules.translations.pdf_renderer import TranslationPdfRenderer
from app.modules.translations.schemas import (
    TextTranslationRequest,
    TextTranslationResponse,
    TranslationListQuery,
    TranslationListResponse,
    TranslationResponse,
)
from app.modules.translations.service import TranslationService

router = APIRouter(tags=["translations"])


@router.post("/translations/translate", response_model=TextTranslationResponse)
async def translate_text(
    request: TextTranslationRequest,
    service: Annotated[TranslationService, Depends(get_translation_service)],
    _user: Annotated[User, Depends(get_authenticated_user)],
) -> TextTranslationResponse:
    """Translate free-form English text for an authenticated user."""
    try:
        return await service.translate_text(request.text)
    except TranslationInputError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from error
    except TranslationModelUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)
        ) from error


@router.post("/articles/{article_id}/translate", response_model=TranslationResponse)
async def translate_article(
    article_id: uuid.UUID,
    service: Annotated[TranslationService, Depends(get_translation_service)],
    _user: Annotated[User, Depends(get_authenticated_user)],
) -> TranslationResponse:
    """Translate one published English article for an authenticated user."""
    try:
        return await service.translate_article(_user.id, article_id)
    except ArticleNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except TranslationInputError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    except TranslationModelUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error


@router.get("/translations", response_model=TranslationListResponse)
async def list_translations(
    query: Annotated[TranslationListQuery, Depends()],
    user: Annotated[User, Depends(get_authenticated_user)],
    service: Annotated[TranslationService, Depends(get_translation_service)],
) -> TranslationListResponse:
    """List the authenticated user's saved translation history."""
    return await service.list_translations(user.id, query)


@router.get("/translations/{translation_id}", response_model=TranslationResponse)
async def get_translation(
    translation_id: uuid.UUID,
    service: Annotated[TranslationService, Depends(get_translation_service)],
    user: Annotated[User, Depends(get_authenticated_user)],
) -> TranslationResponse:
    """Return one saved translation for its authenticated owner."""
    try:
        return await service.get_translation(user.id, translation_id)
    except TranslationNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.get(
    "/translations/{translation_id}/export.pdf",
    response_class=Response,
    responses={
        200: {
            "description": "Bilingual PDF download.",
            "content": {"application/pdf": {}},
        },
        404: {"description": "Translation does not exist or is owned by another user."},
    },
)
async def export_translation_pdf(
    translation_id: uuid.UUID,
    service: Annotated[TranslationService, Depends(get_translation_service)],
    renderer: Annotated[TranslationPdfRenderer, Depends(get_translation_pdf_renderer)],
    user: Annotated[User, Depends(get_authenticated_user)],
) -> Response:
    """Generate and download a PDF for one saved translation owned by the bearer user."""
    try:
        translation = await service.get_translation(user.id, translation_id)
    except TranslationNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    return Response(
        content=renderer.render(translation),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="translation-{translation_id}.pdf"'},
    )
