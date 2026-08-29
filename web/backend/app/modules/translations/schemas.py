"""Response schemas for English-to-Vietnamese article translation."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TranslationResponse(BaseModel):
    """Vietnamese translation generated for a published source article."""

    id: uuid.UUID
    article_id: uuid.UUID
    article_title: str
    original_text_en: str
    translated_text_vi: str = Field(min_length=1)
    model_id: str
    chunks_translated: int = Field(ge=1)
    created_at: datetime


class TextTranslationRequest(BaseModel):
    """Validated free-form English text submitted for immediate translation."""

    text: str = Field(min_length=1, max_length=100_000)


class TextTranslationResponse(BaseModel):
    """Immediate translation result that is not attached to an article record."""

    original_text_en: str
    translated_text_vi: str = Field(min_length=1)
    model_id: str
    chunks_translated: int = Field(ge=1)


class TranslationListQuery(BaseModel):
    """Validated pagination for a user's saved translation history."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class TranslationListItem(BaseModel):
    """Compact saved translation shown in a user's history."""

    id: uuid.UUID
    article_id: uuid.UUID
    article_title: str
    translated_text_vi: str
    model_id: str
    created_at: datetime


class TranslationListResponse(BaseModel):
    """Paginated saved translations owned by the authenticated user."""

    items: list[TranslationListItem]
    page: int
    page_size: int
    total_items: int
    total_pages: int
