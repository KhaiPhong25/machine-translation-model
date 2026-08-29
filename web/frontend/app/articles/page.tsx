"use client";

import React from "react";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { CaretLeft, CaretRight, MagnifyingGlass } from "@phosphor-icons/react";
import { ArticleCard } from "@/components/article-card";
import { ApiError, articlesApi, type ArticleListResponse, type ArticleSort } from "@/lib/api-client";

const PAGE_SIZE = 12;

export default function ArticlesPage() {
  const [searchInput, setSearchInput] = useState("");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<ArticleSort>("newest");
  const [page, setPage] = useState(1);
  const [response, setResponse] = useState<ArticleListResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const loadArticles = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setResponse(await articlesApi.list({ q: query || undefined, page, page_size: PAGE_SIZE, sort }));
    } catch (requestError) {
      setResponse(null);
      setError(requestError instanceof ApiError ? requestError.message : "Unable to load articles.");
    } finally {
      setLoading(false);
    }
  }, [page, query, sort]);

  useEffect(() => {
    void loadArticles();
  }, [loadArticles]);

  function submitSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPage(1);
    setQuery(searchInput.trim());
  }

  function changeSort(nextSort: ArticleSort) {
    setPage(1);
    setSort(nextSort);
  }

  return <main className="page-shell py-12"><div className="max-w-3xl"><p className="eyebrow text-primary">Medical library</p><h1 className="mt-2 text-3xl font-bold">Browse articles</h1><p className="mt-2 text-muted">Search and explore Open Access medical research from the article database.</p></div>
    <div className="mt-8 flex flex-col gap-3 sm:flex-row"><form onSubmit={submitSearch} className="flex flex-1 items-center gap-3 rounded-lg border border-line bg-white px-4 py-3 shadow-sm"><MagnifyingGlass className="text-muted" /><input value={searchInput} onChange={(event) => setSearchInput(event.target.value)} className="w-full outline-none" placeholder="Search articles, authors, or topics" aria-label="Search articles" /><button className="font-bold text-primary">Search</button></form><select value={sort} onChange={(event) => changeSort(event.target.value as ArticleSort)} className="focus-ring rounded-lg border border-line bg-white px-4 py-3 font-semibold" aria-label="Sort articles"><option value="newest">Newest first</option><option value="oldest">Oldest first</option><option value="title_asc">Title A–Z</option><option value="title_desc">Title Z–A</option><option value="relevance">Relevance</option></select></div>
    {loading ? <div className="card mt-8 p-12 text-center text-muted">Loading articles…</div> : error ? <div className="card mt-8 p-12 text-center text-rose-600">{error}</div> : response?.items.length ? <><p className="mt-7 text-sm text-muted">{response.total_items} article{response.total_items === 1 ? "" : "s"} found</p><div className="mt-5 grid gap-6 md:grid-cols-2 lg:grid-cols-3">{response.items.map((article) => <ArticleCard key={article.id} article={article} />)}</div><nav className="mt-10 flex items-center justify-center gap-4" aria-label="Article pagination"><button onClick={() => setPage((current) => current - 1)} disabled={page <= 1} className="focus-ring flex items-center gap-1 rounded-lg border border-line px-4 py-2 text-sm font-bold text-primary disabled:cursor-not-allowed disabled:opacity-40"><CaretLeft /> Previous</button><span className="text-sm font-semibold text-muted">Page {response.page} of {response.total_pages}</span><button onClick={() => setPage((current) => current + 1)} disabled={page >= response.total_pages} className="focus-ring flex items-center gap-1 rounded-lg border border-line px-4 py-2 text-sm font-bold text-primary disabled:cursor-not-allowed disabled:opacity-40">Next <CaretRight /></button></nav></> : <div className="card mt-8 p-12 text-center text-muted">No articles match your search.</div>}
  </main>;
}
