"""Unit tests for Europe PMC Open Access article retrieval."""

import json

import httpx
import pytest

from app.modules.articles.europe_pmc_client import EuropePmcClient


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
async def test_europe_pmc_client_backfills_when_a_topic_has_no_usable_article() -> None:
    """Use the Open Access pool when topic-specific results cannot meet the target."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            query = request.url.params["query"]
            if query != "OPEN_ACCESS:y AND HAS_FT:y":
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
    assert articles[0].category_slug == "medical-research"
