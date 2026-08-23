"""Integration tests for public article listing and database queries."""

from collections.abc import AsyncIterator
from datetime import date

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.database import get_database_session
from app.core.models import Base
from app.main import app
from app.modules.articles.models import Article, ArticleAuthor, Author, Category
from app.modules.favorites.models import Favorite


@pytest.fixture
async def article_database_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """Provide an isolated database populated with representative articles."""
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        cardiology = Category(name="Cardiology", slug="cardiology")
        neurology = Category(name="Neurology", slug="neurology")
        nutrition = Category(name="Nutrition", slug="nutrition")
        alice = Author(display_name="Alice Medical", orcid="0000-0001")
        bob = Author(display_name="Bob Researcher", orcid="0000-0002")
        session.add_all(
            [
                build_article(
                    external_id="heart-1",
                    title="Heart Therapy Advances",
                    abstract="New cardiac treatment research.",
                    content="Myocardial recovery improved after treatment.",
                    category=cardiology,
                    author=alice,
                    publication_date=date(2025, 1, 10),
                    featured=True,
                ),
                build_article(
                    external_id="brain-1",
                    title="Brain Health Review",
                    abstract="Neurological health evidence.",
                    content="A systematic review of brain health.",
                    category=neurology,
                    author=bob,
                    publication_date=date(2025, 3, 20),
                ),
                build_article(
                    external_id="diabetes-1",
                    title="Diabetes and Nutrition",
                    abstract="Dietary intervention for diabetes.",
                    content="Nutrition can support glucose management.",
                    category=nutrition,
                    author=alice,
                    publication_date=date(2025, 2, 15),
                    source="pubmed",
                ),
                build_article(
                    external_id="aging-1",
                    title="Aging Population Study",
                    abstract="Population health over time.",
                    content="A longitudinal public health analysis.",
                    category=cardiology,
                    author=bob,
                    publication_date=date(2024, 12, 1),
                ),
                build_article(
                    external_id="undated-1",
                    title="Undated Clinical Note",
                    abstract=None,
                    content="Clinical observations without a publication date.",
                    category=neurology,
                    author=alice,
                    publication_date=None,
                ),
                build_article(
                    external_id="hidden-1",
                    title="Hidden Heart Article",
                    abstract="This must not be public.",
                    content="Confidential myocardial draft.",
                    category=cardiology,
                    author=alice,
                    publication_date=date(2025, 4, 1),
                    status="hidden",
                ),
            ]
        )
        await session.commit()
    yield factory
    await engine.dispose()


def build_article(
    *,
    external_id: str,
    title: str,
    abstract: str | None,
    content: str,
    category: Category,
    author: Author,
    publication_date: date | None,
    source: str = "europe_pmc",
    featured: bool = False,
    status: str = "published",
) -> Article:
    """Build a valid article entity for integration-test setup."""
    article = Article(
        external_source=source,
        external_id=external_id,
        title=title,
        abstract_en=abstract,
        content_en=content,
        category=category,
        publication_date=publication_date,
        source_name=source,
        status=status,
        is_featured=featured,
        is_open_access=True,
        content_hash=external_id.ljust(64, "0"),
    )
    article.author_links.append(ArticleAuthor(author=author, position=0))
    return article


@pytest.fixture
async def article_client(
    article_database_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncClient]:
    """Provide an API client connected to the article test database."""

    async def override_database_session() -> AsyncIterator[AsyncSession]:
        async with article_database_factory() as session:
            yield session

    app.dependency_overrides[get_database_session] = override_database_session
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_returns_only_published_articles_newest_first(
    article_client: AsyncClient,
) -> None:
    response = await article_client.get("/api/v1/articles")

    assert response.status_code == 200
    body = response.json()
    assert body["total_items"] == 5
    assert body["total_pages"] == 1
    assert [item["title"] for item in body["items"]] == [
        "Brain Health Review",
        "Diabetes and Nutrition",
        "Heart Therapy Advances",
        "Aging Population Study",
        "Undated Clinical Note",
    ]
    assert "content_en" not in body["items"][0]
    assert body["items"][0]["authors"][0]["display_name"] == "Bob Researcher"


@pytest.mark.asyncio
async def test_list_paginates_with_stable_metadata(article_client: AsyncClient) -> None:
    first = await article_client.get("/api/v1/articles", params={"page": 1, "page_size": 2})
    second = await article_client.get("/api/v1/articles", params={"page": 2, "page_size": 2})
    beyond = await article_client.get("/api/v1/articles", params={"page": 99, "page_size": 2})

    assert first.json()["total_pages"] == 3
    assert len(first.json()["items"]) == 2
    assert len(second.json()["items"]) == 2
    assert {item["id"] for item in first.json()["items"]}.isdisjoint(
        item["id"] for item in second.json()["items"]
    )
    assert beyond.json()["items"] == []
    assert beyond.json()["total_items"] == 5


@pytest.mark.asyncio
async def test_list_combines_category_source_featured_and_date_filters(
    article_client: AsyncClient,
) -> None:
    response = await article_client.get(
        "/api/v1/articles",
        params={
            "category": "cardiology",
            "source": "EUROPE_PMC",
            "featured": "true",
            "published_from": "2025-01-01",
            "published_to": "2025-01-31",
        },
    )

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["items"]] == ["Heart Therapy Advances"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("sort", "expected_first"),
    [
        ("oldest", "Aging Population Study"),
        ("title_asc", "Aging Population Study"),
        ("title_desc", "Undated Clinical Note"),
    ],
)
async def test_list_supports_sort_options(
    article_client: AsyncClient, sort: str, expected_first: str
) -> None:
    response = await article_client.get("/api/v1/articles", params={"sort": sort})

    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == expected_first


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("query", "expected_title"),
    [
        ("therapy", "Heart Therapy Advances"),
        ("neurological", "Brain Health Review"),
        ("MYOCARDIAL", "Heart Therapy Advances"),
        ("Alice Medical", "Diabetes and Nutrition"),
    ],
)
async def test_full_text_search_matches_supported_fields_and_author(
    article_client: AsyncClient, query: str, expected_title: str
) -> None:
    response = await article_client.get("/api/v1/articles", params={"q": query})

    assert response.status_code == 200
    assert expected_title in [item["title"] for item in response.json()["items"]]
    assert all(item["title"] != "Hidden Heart Article" for item in response.json()["items"])


@pytest.mark.asyncio
async def test_search_no_results_returns_empty_page(article_client: AsyncClient) -> None:
    response = await article_client.get("/api/v1/articles", params={"q": "unfindableterm"})

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total_items"] == 0
    assert response.json()["total_pages"] == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page_size": 0},
        {"page_size": 101},
        {"sort": "unsupported"},
        {"sort": "relevance"},
        {"q": "   "},
        {"published_from": "2025-02-01", "published_to": "2025-01-01"},
        {"published_from": "invalid-date"},
    ],
)
async def test_list_rejects_invalid_query_edge_cases(
    article_client: AsyncClient, params: dict[str, object]
) -> None:
    response = await article_client.get("/api/v1/articles", params=params)

    assert response.status_code == 422


async def get_article_id(client: AsyncClient, title: str) -> str:
    """Resolve an article identifier from the public list response."""
    response = await client.get("/api/v1/articles", params={"q": title})
    return next(item["id"] for item in response.json()["items"] if item["title"] == title)


async def register_and_get_tokens(
    client: AsyncClient, email: str = "favorite@example.com"
) -> dict[str, str]:
    """Register an integration-test user and return its token pair."""
    password = "Strong#Pass1"
    registration = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Favorite User",
            "email": email,
            "password": password,
            "password_confirmation": password,
        },
    )
    assert registration.status_code == 201
    login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return login.json()


@pytest.mark.asyncio
async def test_get_article_detail_returns_complete_published_content(
    article_client: AsyncClient,
) -> None:
    article_id = await get_article_id(article_client, "Heart Therapy Advances")

    response = await article_client.get(f"/api/v1/articles/{article_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Heart Therapy Advances"
    assert body["content_en"] == "Myocardial recovery improved after treatment."
    assert body["language"] == "en"
    assert body["external_source"] == "europe_pmc"
    assert body["authors"][0]["display_name"] == "Alice Medical"


@pytest.mark.asyncio
async def test_get_article_detail_hides_unpublished_and_rejects_invalid_ids(
    article_client: AsyncClient,
    article_database_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with article_database_factory() as session:
        hidden_id = await session.scalar(
            select(Article.id).where(Article.title == "Hidden Heart Article")
        )

    hidden = await article_client.get(f"/api/v1/articles/{hidden_id}")
    missing = await article_client.get(f"/api/v1/articles/{'0' * 32}")
    malformed = await article_client.get("/api/v1/articles/not-a-uuid")

    assert hidden.status_code == 404
    assert missing.status_code == 404
    assert malformed.status_code == 422


@pytest.mark.asyncio
async def test_save_is_authenticated_and_idempotent(
    article_client: AsyncClient,
    article_database_factory: async_sessionmaker[AsyncSession],
) -> None:
    article_id = await get_article_id(article_client, "Heart Therapy Advances")
    tokens = await register_and_get_tokens(article_client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    unauthorized = await article_client.post(f"/api/v1/articles/{article_id}/save")
    wrong_token_type = await article_client.post(
        f"/api/v1/articles/{article_id}/save",
        headers={"Authorization": f"Bearer {tokens['refresh_token']}"},
    )
    first = await article_client.post(f"/api/v1/articles/{article_id}/save", headers=headers)
    duplicate = await article_client.post(f"/api/v1/articles/{article_id}/save", headers=headers)

    assert unauthorized.status_code == 401
    assert unauthorized.headers["www-authenticate"] == "Bearer"
    assert wrong_token_type.status_code == 401
    assert first.status_code == 200
    assert duplicate.status_code == 200
    assert duplicate.json() == {"article_id": article_id, "saved": True}
    annotated_list = await article_client.get("/api/v1/articles", headers=headers)
    annotated_article = next(
        item for item in annotated_list.json()["items"] if item["id"] == article_id
    )
    assert annotated_article["is_favorite"] is True
    async with article_database_factory() as session:
        count = await session.scalar(select(func.count()).select_from(Favorite))
    assert count == 1


@pytest.mark.asyncio
async def test_list_favorites_is_paginated_and_scoped_to_the_authenticated_user(
    article_client: AsyncClient,
) -> None:
    first_article_id = await get_article_id(article_client, "Heart Therapy Advances")
    second_article_id = await get_article_id(article_client, "Brain Health Review")
    owner_tokens = await register_and_get_tokens(article_client, "favorites.owner@example.com")
    other_tokens = await register_and_get_tokens(article_client, "favorites.other@example.com")
    owner_headers = {"Authorization": f"Bearer {owner_tokens['access_token']}"}
    other_headers = {"Authorization": f"Bearer {other_tokens['access_token']}"}

    assert (
        await article_client.post(
            f"/api/v1/articles/{first_article_id}/save", headers=owner_headers
        )
    ).status_code == 200
    assert (
        await article_client.post(
            f"/api/v1/articles/{second_article_id}/save", headers=owner_headers
        )
    ).status_code == 200
    assert (
        await article_client.post(
            f"/api/v1/articles/{first_article_id}/save", headers=other_headers
        )
    ).status_code == 200

    unauthorized = await article_client.get("/api/v1/favorites")
    first_page = await article_client.get(
        "/api/v1/favorites", headers=owner_headers, params={"page": 1, "page_size": 1}
    )
    second_page = await article_client.get(
        "/api/v1/favorites", headers=owner_headers, params={"page": 2, "page_size": 1}
    )

    assert unauthorized.status_code == 401
    assert first_page.status_code == 200
    assert first_page.json()["total_items"] == 2
    assert first_page.json()["total_pages"] == 2
    assert len(first_page.json()["items"]) == 1
    assert {item["id"] for item in first_page.json()["items"]}.isdisjoint(
        item["id"] for item in second_page.json()["items"]
    )
    assert {first_page.json()["items"][0]["id"], second_page.json()["items"][0]["id"]} == {
        first_article_id,
        second_article_id,
    }


@pytest.mark.asyncio
async def test_unsave_is_idempotent_and_cannot_remove_another_users_favorite(
    article_client: AsyncClient,
    article_database_factory: async_sessionmaker[AsyncSession],
) -> None:
    article_id = await get_article_id(article_client, "Brain Health Review")
    owner_tokens = await register_and_get_tokens(article_client, "owner@example.com")
    other_tokens = await register_and_get_tokens(article_client, "other@example.com")
    owner_headers = {"Authorization": f"Bearer {owner_tokens['access_token']}"}
    other_headers = {"Authorization": f"Bearer {other_tokens['access_token']}"}
    assert (
        await article_client.post(f"/api/v1/articles/{article_id}/save", headers=owner_headers)
    ).status_code == 200

    other_unsave = await article_client.delete(
        f"/api/v1/articles/{article_id}/save", headers=other_headers
    )
    async with article_database_factory() as session:
        count_after_other = await session.scalar(select(func.count()).select_from(Favorite))
    owner_unsave = await article_client.delete(
        f"/api/v1/articles/{article_id}/save", headers=owner_headers
    )
    repeated = await article_client.delete(
        f"/api/v1/articles/{article_id}/save", headers=owner_headers
    )

    assert other_unsave.status_code == 204
    assert count_after_other == 1
    assert owner_unsave.status_code == 204
    assert repeated.status_code == 204
    async with article_database_factory() as session:
        final_count = await session.scalar(select(func.count()).select_from(Favorite))
    assert final_count == 0


@pytest.mark.asyncio
async def test_save_and_unsave_return_not_found_for_unpublished_article(
    article_client: AsyncClient,
    article_database_factory: async_sessionmaker[AsyncSession],
) -> None:
    tokens = await register_and_get_tokens(article_client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    async with article_database_factory() as session:
        hidden_id = await session.scalar(
            select(Article.id).where(Article.title == "Hidden Heart Article")
        )

    save = await article_client.post(f"/api/v1/articles/{hidden_id}/save", headers=headers)
    unsave = await article_client.delete(f"/api/v1/articles/{hidden_id}/save", headers=headers)

    assert save.status_code == 404
    assert unsave.status_code == 404
