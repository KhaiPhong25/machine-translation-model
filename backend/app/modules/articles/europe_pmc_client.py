"""Europe PMC Open Access retrieval client for article seed data."""

import asyncio
import re
from dataclasses import dataclass, replace
from datetime import date
from xml.etree import ElementTree

import httpx

EUROPE_PMC_API_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest"
TOPIC_QUERIES = (
    ("Cardiovascular Health", "cardiovascular OR cardiac OR heart"),
    ("Oncology", "cancer OR oncology OR tumor"),
    ("Neurology", "neurology OR neurological OR brain"),
    ("Nutrition", "nutrition OR diet OR diabetes"),
    ("Public Health", "public health OR epidemiology OR prevention"),
)
GENERAL_MEDICAL_QUERY = " OR ".join(f"({query})" for _, query in TOPIC_QUERIES)
SEED_TOKEN_BUCKETS = ("under_200", "exactly_200", "over_200")
SEED_BUCKET_WORD_TARGETS = {"under_200": 160, "exactly_200": 200, "over_200": 360}


@dataclass(frozen=True)
class ImportedAuthor:
    """Author metadata extracted from a Europe PMC search result."""

    display_name: str
    orcid: str | None


@dataclass(frozen=True)
class ImportedArticle:
    """Clean Open Access article data ready for persistence by the article service."""

    category_name: str
    category_slug: str
    external_id: str
    pmid: str | None
    pmcid: str
    doi: str | None
    title: str
    abstract_en: str | None
    content_en: str
    authors: tuple[ImportedAuthor, ...]
    source_name: str | None
    source_url: str
    license: str | None
    publication_date: date | None
    source_metadata: dict[str, str | bool | None]


class EuropePmcClient:
    """Fetch English medical Open Access articles and their XML full text from Europe PMC."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def fetch_open_access_articles(self, target_count: int = 20) -> list[ImportedArticle]:
        """Fetch a balanced set of Open Access full-text articles across medical topics."""
        if target_count < 1:
            return []
        articles: list[ImportedArticle] = []
        seen_pmcids: set[str] = set()
        per_topic = max(1, target_count // len(TOPIC_QUERIES))
        for category_name, topic_query in TOPIC_QUERIES:
            if len(articles) >= target_count:
                break
            results = await self._search(topic_query, page_size=max(per_topic * 3, 10))
            added_for_topic = 0
            for result in results:
                if added_for_topic >= per_topic or len(articles) >= target_count:
                    break
                article = await self._build_article(category_name, result)
                if article is None or article.pmcid in seen_pmcids:
                    continue
                articles.append(article)
                seen_pmcids.add(article.pmcid)
                added_for_topic += 1
        if len(articles) < target_count:
            fallback_results = await self._search(
                topic_query=GENERAL_MEDICAL_QUERY,
                page_size=max((target_count - len(articles)) * 3, 10),
            )
            for result in fallback_results:
                if len(articles) >= target_count:
                    break
                article = await self._build_article("General Medicine", result)
                if article is None or article.pmcid in seen_pmcids:
                    continue
                articles.append(article)
                seen_pmcids.add(article.pmcid)
        return articles

    async def fetch_token_bucketed_articles(
        self, target_count: int = 15
    ) -> list[ImportedArticle]:
        """Fetch Open Access articles and create balanced model-length demo excerpts."""
        candidates = await self.fetch_open_access_articles(max(target_count * 2, target_count))
        return build_token_bucketed_seed_set(candidates, target_count)

    async def _search(self, topic_query: str | None, page_size: int) -> list[dict[str, object]]:
        query = "OPEN_ACCESS:y AND HAS_FT:y"
        if topic_query is not None:
            query = f"{query} AND ({topic_query})"
        response = await self._client.get(
            f"{EUROPE_PMC_API_URL}/search",
            params={
                "query": query,
                "format": "json",
                "pageSize": str(page_size),
                "resultType": "core",
            },
        )
        response.raise_for_status()
        payload = response.json()
        return list(payload.get("resultList", {}).get("result", []))

    async def _build_article(
        self, category_name: str, result: dict[str, object]
    ) -> ImportedArticle | None:
        if self._as_text(result.get("language")) not in {"eng", "en"}:
            return None
        pmcid = self._as_text(result.get("pmcid"))
        title = self._clean_text(self._as_text(result.get("title")))
        if pmcid is None or title is None:
            return None
        full_text = await self._fetch_full_text(pmcid)
        if full_text is None:
            return None
        source_name = self._journal_title(result)
        return ImportedArticle(
            category_name=category_name,
            category_slug=self._slugify(category_name),
            external_id=pmcid,
            pmid=self._as_text(result.get("pmid")),
            pmcid=pmcid,
            doi=self._normalize_doi(self._as_text(result.get("doi"))),
            title=title,
            abstract_en=self._clean_text(self._as_text(result.get("abstractText"))),
            content_en=full_text,
            authors=self._authors(result),
            source_name=source_name,
            source_url=f"https://europepmc.org/articles/{pmcid}",
            license=self._as_text(result.get("license")),
            publication_date=self._publication_date(result),
            source_metadata={
                "provider": "Europe PMC",
                "is_open_access": self._as_text(result.get("isOpenAccess")) == "Y",
                "has_full_text": True,
                "citation_count": self._as_text(result.get("citedByCount")),
            },
        )

    async def _fetch_full_text(self, pmcid: str) -> str | None:
        response: httpx.Response | None = None
        for attempt in range(3):
            try:
                response = await self._client.get(
                    f"{EUROPE_PMC_API_URL}/{pmcid}/fullTextXML"
                )
            except httpx.TransportError:
                response = None
            if response is not None and response.status_code == httpx.codes.NOT_FOUND:
                return None
            if response is not None and response.status_code < 400:
                break
            is_retryable = (
                response is None
                or response.status_code == 429
                or response.status_code >= 500
            )
            if not is_retryable:
                response.raise_for_status()
            if attempt < 2:
                await asyncio.sleep(0.5 * (2**attempt))
        if response is None or response.status_code >= 400:
            return None
        try:
            root = ElementTree.fromstring(response.content)
        except ElementTree.ParseError:
            return None
        body = next((node for node in root.iter() if self._local_name(node.tag) == "body"), None)
        if body is None:
            return None
        text = self._clean_text(" ".join(body.itertext()))
        return text if text and len(text) >= 200 else None

    @staticmethod
    def _authors(result: dict[str, object]) -> tuple[ImportedAuthor, ...]:
        author_list = result.get("authorList")
        if not isinstance(author_list, dict):
            return ()
        raw_authors = author_list.get("author")
        if not isinstance(raw_authors, list):
            return ()
        authors: list[ImportedAuthor] = []
        for raw_author in raw_authors:
            if not isinstance(raw_author, dict):
                continue
            name = EuropePmcClient._as_text(raw_author.get("fullName"))
            if name is None:
                continue
            author_id = raw_author.get("authorId")
            orcid = (
                EuropePmcClient._as_text(author_id.get("value"))
                if isinstance(author_id, dict) and author_id.get("type") == "ORCID"
                else None
            )
            authors.append(ImportedAuthor(display_name=name, orcid=orcid))
        return tuple(authors)

    @staticmethod
    def _publication_date(result: dict[str, object]) -> date | None:
        for field_name in (
            "firstPublicationDate",
            "electronicPublicationDate",
            "printPublicationDate",
        ):
            raw_date = EuropePmcClient._as_text(result.get(field_name))
            if raw_date is None:
                continue
            try:
                return date.fromisoformat(raw_date[:10])
            except ValueError:
                continue
        return None

    @staticmethod
    def _journal_title(result: dict[str, object]) -> str | None:
        journal_info = result.get("journalInfo")
        if not isinstance(journal_info, dict):
            return None
        journal = journal_info.get("journal")
        return EuropePmcClient._as_text(journal.get("title")) if isinstance(journal, dict) else None

    @staticmethod
    def _clean_text(value: str | None) -> str | None:
        if value is None:
            return None
        text = re.sub(r"<[^>]+>", " ", value)
        text = re.sub(r"\s+", " ", text).strip()
        return text or None

    @staticmethod
    def _as_text(value: object) -> str | None:
        return value.strip() if isinstance(value, str) and value.strip() else None

    @staticmethod
    def _normalize_doi(doi: str | None) -> str | None:
        return doi.casefold() if doi else None

    @staticmethod
    def _slugify(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")

    @staticmethod
    def _local_name(tag: str) -> str:
        return tag.rsplit("}", maxsplit=1)[-1]


def build_token_bucketed_seed_set(
    articles: list[ImportedArticle], target_count: int = 15
) -> list[ImportedArticle]:
    """Return balanced source-order excerpts measured with a whitespace-token proxy.

    MADLAD uses SentencePiece, which is intentionally not loaded by the web backend. These seed
    labels therefore use whitespace-delimited words as a transparent token estimate. Runtime
    inference remains protected by the translation service's smaller chunk limit.
    """
    if target_count < 1:
        return []
    selected: list[ImportedArticle] = []
    used_ids: set[str] = set()
    articles_by_category: dict[str, list[ImportedArticle]] = {}
    for article in articles:
        articles_by_category.setdefault(article.category_slug, []).append(article)
    interleaved = [
        category_articles[index]
        for index in range(max(map(len, articles_by_category.values()), default=0))
        for category_articles in articles_by_category.values()
        if index < len(category_articles)
    ]
    for article in interleaved:
        if len(selected) >= target_count:
            break
        bucket = SEED_TOKEN_BUCKETS[len(selected) % len(SEED_TOKEN_BUCKETS)]
        target_words = SEED_BUCKET_WORD_TARGETS[bucket]
        words = article.content_en.split()
        minimum_words = 201 if bucket == "over_200" else target_words
        if article.external_id in used_ids or len(words) < minimum_words:
            continue
        excerpt = " ".join(words[:target_words])
        metadata = {
            **article.source_metadata,
            "seed_token_bucket": bucket,
            "seed_estimated_token_count": len(excerpt.split()),
            "source_word_count": len(words),
            "content_is_seed_excerpt": len(words) > target_words,
        }
        selected.append(replace(article, content_en=excerpt, source_metadata=metadata))
        used_ids.add(article.external_id)
    return selected
