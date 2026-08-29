"""Unit tests for Europe PMC Open Access article retrieval."""

import json
from datetime import date

import httpx
import pytest

from app.modules.articles.europe_pmc_client import (
    GENERAL_MEDICAL_QUERY,
    EuropePmcClient,
    ImportedArticle,
    build_token_bucketed_seed_set,
)


def token_bucket_candidate(index: int, word_count: int = 500) -> ImportedArticle:
    """Build a unique Open Access candidate with predictable whitespace-token length."""
    return ImportedArticle(
        category_name="Medical Research",
        category_slug="medical-research",
        external_id=f"PMC{index:06d}",
        pmid=str(index),
        pmcid=f"PMC{index:06d}",
        doi=f"10.1000/{index}",
        title=f"Open Access study {index}",
        abstract_en="Abstract",
        content_en=" ".join(f"word-{index}-{word}" for word in range(word_count)),
        authors=(),
        source_name="Open Access Journal",
        source_url=f"https://europepmc.org/articles/PMC{index:06d}",
        license="cc by",
        publication_date=date(2026, 1, 1),
        source_metadata={"provider": "Europe PMC", "is_open_access": True},
    )


def test_token_bucketed_seed_set_contains_five_articles_per_length_group() -> None:
    articles = [token_bucket_candidate(index) for index in range(1, 16)]

    selected = build_token_bucketed_seed_set(articles, target_count=15)

    counts = [len(article.content_en.split()) for article in selected]
    buckets = [article.source_metadata["seed_token_bucket"] for article in selected]
    assert len(selected) == 15
    assert counts.count(160) == 5
    assert counts.count(200) == 5
    assert counts.count(360) == 5
    assert buckets.count("under_200") == 5
    assert buckets.count("exactly_200") == 5
    assert buckets.count("over_200") == 5


@pytest.mark.asyncio
async def test_europe_pmc_client_extracts_open_access_full_text_and_metadata() -> None:
    """Parse Europe PMC search metadata and XML body into a seed-ready article."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            return httpx.Response(
                200,
                json={
                    "resultList": {
                        "result": [
                            {
                                "pmcid": "PMC123456",
                                "language": "eng",
                                "pmid": "123456",
                                "doi": "10.1000/EXAMPLE",
                                "title": "Heart Health Study",
                                "abstractText": "<p>A clinical abstract.</p>",
                                "isOpenAccess": "Y",
                                "license": "cc by",
                                "firstPublicationDate": "2024-01-15",
                                "citedByCount": 12,
                                "journalInfo": {"journal": {"title": "Medical Journal"}},
                                "authorList": {
                                    "author": [
                                        {
                                            "fullName": "Jane Researcher",
                                            "authorId": {"type": "ORCID", "value": "0000-0001"},
                                        }
                                    ]
                                },
                            }
                        ]
                    }
                },
            )
        assert request.url.path.endswith("/PMC123456/fullTextXML")
        return httpx.Response(
            200,
            content=b"<article><body><sec><title>Methods</title><p>"
            + b"A" * 210
            + b"</p></sec></body></article>",
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        articles = await EuropePmcClient(client).fetch_open_access_articles(target_count=1)

    assert len(articles) == 1
    article = articles[0]
    assert article.pmcid == "PMC123456"
    assert article.doi == "10.1000/example"
    assert article.abstract_en == "A clinical abstract."
    assert article.source_name == "Medical Journal"
    assert article.authors[0].orcid == "0000-0001"
    assert article.source_metadata["is_open_access"] is True
    assert article.content_en.startswith("Methods")


@pytest.mark.asyncio
async def test_europe_pmc_client_skips_response_without_usable_body() -> None:
    """Do not seed records whose claimed full text has no article body."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            return httpx.Response(
                200,
                content=json.dumps(
                    {
                        "resultList": {
                            "result": [
                                {"pmcid": "PMC123456", "title": "Empty body", "language": "eng"}
                            ]
                        }
                    }
                ),
            )
        return httpx.Response(200, content=b"<article><front /></article>")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        articles = await EuropePmcClient(client).fetch_open_access_articles(target_count=1)

    assert articles == []


@pytest.mark.asyncio
async def test_europe_pmc_client_retries_temporary_full_text_failure() -> None:
    """Retry a temporary Europe PMC 503 instead of aborting the complete seed run."""
    full_text_attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal full_text_attempts
        if request.url.path.endswith("/search"):
            return httpx.Response(200, json={"resultList": {"result": [{
                "pmcid": "PMC123456", "title": "Retried study", "language": "eng",
            }]}})
        full_text_attempts += 1
        if full_text_attempts == 1:
            return httpx.Response(503)
        return httpx.Response(
            200, content=b"<article><body><p>" + b"word " * 210 + b"</p></body></article>"
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        articles = await EuropePmcClient(client).fetch_open_access_articles(target_count=1)

    assert len(articles) == 1
    assert full_text_attempts == 2


@pytest.mark.asyncio
async def test_europe_pmc_client_backfills_when_a_topic_has_no_usable_article() -> None:
    """Use the Open Access pool when topic-specific results cannot meet the target."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            query = request.url.params["query"]
            if query != f"OPEN_ACCESS:y AND HAS_FT:y AND ({GENERAL_MEDICAL_QUERY})":
                return httpx.Response(200, json={"resultList": {"result": []}})
            return httpx.Response(
                200,
                json={
                    "resultList": {
                        "result": [
                            {"pmcid": "PMC789012", "title": "General study", "language": "eng"}
                        ]
                    }
                },
            )
        return httpx.Response(
            200,
            content=b"<article><body><p>" + b"B" * 210 + b"</p></body></article>",
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        articles = await EuropePmcClient(client).fetch_open_access_articles(target_count=1)

    assert len(articles) == 1
    assert articles[0].category_slug == "general-medicine"
