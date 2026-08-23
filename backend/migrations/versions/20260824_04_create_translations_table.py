"""Create persisted user translation history."""

import sqlalchemy as sa
from alembic import op

revision = "20260824_04"
down_revision = "20260823_03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create translation snapshots owned by authenticated users."""
    op.create_table(
        "translations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("article_id", sa.Uuid(), nullable=False),
        sa.Column("article_title", sa.Text(), nullable=False),
        sa.Column("article_authors", sa.Text(), nullable=True),
        sa.Column("source_name", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("original_text_en", sa.Text(), nullable=False),
        sa.Column("translated_text_vi", sa.Text(), nullable=False),
        sa.Column("model_id", sa.String(length=255), nullable=False),
        sa.Column("chunks_translated", sa.Integer(), nullable=False),
        sa.Column("source_content_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["article_id"], ["articles.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_translations_user_created", "translations", ["user_id", "created_at"])
    op.create_index("ix_translations_article_id", "translations", ["article_id"])


def downgrade() -> None:
    """Remove persisted translation history."""
    op.drop_table("translations")
