"""Create medical article browsing tables and full-text index.

Revision ID: 20260823_02
Revises: 20260823_01
Create Date: 2026-08-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260823_02"
down_revision: str | None = "20260823_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create article entities, relationships, indexes, and English full-text search."""
    op.create_table(
        "categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_categories_slug", "categories", ["slug"], unique=True)
    op.create_table(
        "authors",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("orcid", sa.String(length=50)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("orcid"),
    )
    op.create_index("ix_authors_display_name", "authors", ["display_name"])
    op.create_table(
        "articles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Uuid()),
        sa.Column("external_source", sa.String(length=50), nullable=False),
        sa.Column("external_id", sa.String(length=100), nullable=False),
        sa.Column("pmid", sa.String(length=20)),
        sa.Column("pmcid", sa.String(length=30)),
        sa.Column("doi", sa.String(length=255)),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("abstract_en", sa.Text()),
        sa.Column("content_en", sa.Text(), nullable=False),
        sa.Column("content_structure", postgresql.JSONB(), nullable=False),
        sa.Column("language", sa.String(length=10), nullable=False),
        sa.Column("source_name", sa.String(length=255)),
        sa.Column("source_url", sa.Text()),
        sa.Column("license", sa.String(length=100)),
        sa.Column("is_open_access", sa.Boolean(), nullable=False),
        sa.Column("publication_date", sa.Date()),
        sa.Column("thumbnail_url", sa.Text()),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("is_featured", sa.Boolean(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("source_metadata", postgresql.JSONB(), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("language = 'en'", name="ck_articles_english_source"),
        sa.CheckConstraint(
            "status != 'published' OR (length(trim(title)) > 0 AND length(trim(content_en)) > 0)",
            name="ck_articles_published_content",
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'hidden', 'archived')",
            name="ck_articles_status",
        ),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("doi"),
        sa.UniqueConstraint(
            "external_source", "external_id", name="uq_articles_external_source_id"
        ),
        sa.UniqueConstraint("pmcid"),
        sa.UniqueConstraint("pmid"),
    )
    op.create_index("ix_articles_category_id", "articles", ["category_id"])
    op.create_index("ix_articles_category_status", "articles", ["category_id", "status"])
    op.create_index("ix_articles_status_publication", "articles", ["status", "publication_date"])
    op.create_table(
        "article_authors",
        sa.Column("article_id", sa.Uuid(), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["article_id"], ["articles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["author_id"], ["authors.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("article_id", "author_id"),
        sa.UniqueConstraint("article_id", "position", name="uq_article_authors_position"),
    )
    op.execute(
        "CREATE INDEX ix_articles_full_text ON articles USING gin "
        "(to_tsvector('english', coalesce(title, '') || ' ' || "
        "coalesce(abstract_en, '') || ' ' || coalesce(content_en, '')))"
    )


def downgrade() -> None:
    """Remove article browsing tables and their dependent indexes."""
    op.drop_table("article_authors")
    op.drop_table("articles")
    op.drop_table("authors")
    op.drop_table("categories")
