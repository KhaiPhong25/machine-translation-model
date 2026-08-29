"""SQLAlchemy models owned by the translation-history module."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models import Base


class Translation(Base):
    """An immutable user-owned result generated from a published English article."""

    __tablename__ = "translations"
    __table_args__ = (
        Index("ix_translations_user_created", "user_id", "created_at"),
        Index("ix_translations_article_id", "article_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    article_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("articles.id", ondelete="RESTRICT"))
    article_title: Mapped[str] = mapped_column(Text)
    article_authors: Mapped[str | None] = mapped_column(Text)
    source_name: Mapped[str | None] = mapped_column(String(255))
    source_url: Mapped[str | None] = mapped_column(Text)
    original_text_en: Mapped[str] = mapped_column(Text)
    translated_text_vi: Mapped[str] = mapped_column(Text)
    model_id: Mapped[str] = mapped_column(String(255))
    chunks_translated: Mapped[int] = mapped_column(Integer)
    source_content_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
