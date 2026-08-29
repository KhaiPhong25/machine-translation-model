"""Unit tests for PostgreSQL-specific article full-text expressions."""

from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.modules.articles.models import Article
from app.modules.articles.repository import article_search_document, postgres_search_query


def test_postgresql_search_uses_index_compatible_tsvector_and_tsquery() -> None:
    predicate = article_search_document().bool_op("@@")(postgres_search_query("heart disease"))
    statement = select(Article.id).where(predicate)

    compiled = str(
        statement.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
    )

    assert "to_tsvector('english'::regconfig" in compiled
    assert "websearch_to_tsquery('english'::regconfig, 'heart disease')" in compiled
    assert "@@" in compiled
