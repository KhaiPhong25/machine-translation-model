"""SQLAlchemy models owned by the medical article module."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models import Base

json_type = JSON().with_variant(JSONB(), "postgresql")


class Category(Base):
    """Medical topic used to group published articles."""

    __tablename__ = "categories"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    articles: Mapped[list["Article"]] = relationship(back_populates="category")


class Author(Base):
    """Author identity shared by one or more medical articles."""

    __tablename__ = "authors"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    display_name: Mapped[str] = mapped_column(String(255), index=True)
    orcid: Mapped[str | None] = mapped_column(String(50), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    article_links: Mapped[list["ArticleAuthor"]] = relationship(
        back_populates="author", cascade="all, delete-orphan"
    )


class ArticleAuthor(Base):
    """Ordered association between an article and one of its authors."""

    __tablename__ = "article_authors"
    __table_args__ = (
        UniqueConstraint("article_id", "position", name="uq_article_authors_position"),
    )

    article_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("articles.id", ondelete="CASCADE"), primary_key=True
    )
    author_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("authors.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(Integer)
    article: Mapped["Article"] = relationship(back_populates="author_links")
    author: Mapped[Author] = relationship(back_populates="article_links")


class Article(Base):
    """Immutable English source article available for browsing and translation."""

    __tablename__ = "articles"
    __table_args__ = (
        UniqueConstraint("external_source", "external_id", name="uq_articles_external_source_id"),
        CheckConstraint(
            "status IN ('draft', 'published', 'hidden', 'archived')",
            name="ck_articles_status",
        ),
        CheckConstraint("language = 'en'", name="ck_articles_english_source"),
        CheckConstraint(
            "status != 'published' OR (length(trim(title)) > 0 AND length(trim(content_en)) > 0)",
            name="ck_articles_published_content",
        ),
        Index("ix_articles_status_publication", "status", "publication_date"),
        Index("ix_articles_category_status", "category_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), index=True
    )
    external_source: Mapped[str] = mapped_column(String(50))
    external_id: Mapped[str] = mapped_column(String(100))
    pmid: Mapped[str | None] = mapped_column(String(20), unique=True)
    pmcid: Mapped[str | None] = mapped_column(String(30), unique=True)
    doi: Mapped[str | None] = mapped_column(String(255), unique=True)
    title: Mapped[str] = mapped_column(Text)
    abstract_en: Mapped[str | None] = mapped_column(Text)
    content_en: Mapped[str] = mapped_column(Text)
    content_structure: Mapped[list[dict[str, Any]]] = mapped_column(json_type, default=list)
    language: Mapped[str] = mapped_column(String(10), default="en")
    source_name: Mapped[str | None] = mapped_column(String(255))
    source_url: Mapped[str | None] = mapped_column(Text)
    license: Mapped[str | None] = mapped_column(String(100))
    is_open_access: Mapped[bool] = mapped_column(Boolean, default=False)
    publication_date: Mapped[date | None] = mapped_column(Date)
    thumbnail_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    content_hash: Mapped[str] = mapped_column(String(64))
    source_metadata: Mapped[dict[str, Any]] = mapped_column(json_type, default=dict)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    category: Mapped[Category | None] = relationship(back_populates="articles")
    author_links: Mapped[list[ArticleAuthor]] = relationship(
        back_populates="article",
        cascade="all, delete-orphan",
        order_by=ArticleAuthor.position,
    )

    @property
    def authors(self) -> list[Author]:
        """Return authors in their declared publication order."""
        return [link.author for link in self.author_links]
