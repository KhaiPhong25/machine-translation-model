"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { CaretLeft, CaretRight, Heart, MagnifyingGlass } from "@phosphor-icons/react";
import { ArticleCard } from "@/components/article-card";
import { useApp } from "@/components/app-provider";
import { ApiError, favoritesApi, type ArticleListResponse } from "@/lib/api-client";

const PAGE_SIZE = 12;

export default function FavoritesPage() {
  const { authenticated, setFavoriteArticles } = useApp();
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [response, setResponse] = useState<ArticleListResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const loadFavorites = useCallback(async () => {
    if (!authenticated) { setLoading(false); setResponse(null); return; }
    setLoading(true); setError(null);
    try {
      const next = await favoritesApi.list(page, PAGE_SIZE);
      setResponse(next); setFavoriteArticles(next.items);
    } catch (requestError) {
      setResponse(null); setError(requestError instanceof ApiError ? requestError.message : "Unable to load favorites.");
    } finally { setLoading(false); }
  }, [authenticated, page, setFavoriteArticles]);

  useEffect(() => { void loadFavorites(); }, [loadFavorites]);
  const items = useMemo(() => response?.items.filter((item) => item.title.toLowerCase().includes(query.toLowerCase())) ?? [], [query, response]);
  const removeFromPage = (id: string) => setResponse((current) => current ? { ...current, items: current.items.filter((item) => item.id !== id) } : null);

  return <main className="page-shell py-12"><div className="flex flex-col justify-between gap-6 sm:flex-row sm:items-end"><div><p className="eyebrow text-primary">My library</p><h1 className="mt-2 text-3xl font-bold">Favorite articles</h1><p className="mt-2 text-muted">Articles saved to your account.</p></div><label className="flex items-center gap-2 rounded-lg border border-line bg-white px-4 py-3 shadow-sm"><MagnifyingGlass className="text-muted" /><input value={query} onChange={(event) => setQuery(event.target.value)} className="w-56 outline-none" placeholder="Search loaded favorites" /></label></div>
    {!authenticated ? <div className="card mt-9 p-12 text-center"><h2 className="text-xl font-bold">Sign in to view favorites</h2><Link href="/auth" className="mt-6 inline-block rounded-lg bg-primary px-5 py-3 font-bold text-white">Sign in</Link></div> : loading ? <div className="card mt-9 p-12 text-center text-muted">Loading favorites…</div> : error ? <div className="card mt-9 p-12 text-center text-rose-600">{error}</div> : items.length ? <><div className="mt-9 grid gap-6 md:grid-cols-2 lg:grid-cols-3">{items.map((article) => <ArticleCard key={article.id} article={article} onSavedChange={(saved) => { if (!saved) removeFromPage(article.id); }} />)}</div><nav className="mt-10 flex items-center justify-center gap-4"><button onClick={() => setPage((value) => value - 1)} disabled={page <= 1} className="focus-ring rounded-lg border border-line px-4 py-2 font-bold text-primary disabled:opacity-40"><CaretLeft /> Previous</button><span>Page {response?.page} of {response?.total_pages}</span><button onClick={() => setPage((value) => value + 1)} disabled={page >= (response?.total_pages ?? 0)} className="focus-ring rounded-lg border border-line px-4 py-2 font-bold text-primary disabled:opacity-40">Next <CaretRight /></button></nav></> : <div className="card mt-9 flex flex-col items-center px-6 py-16 text-center"><span className="grid size-16 place-items-center rounded-full bg-rose-50 text-rose-500"><Heart size={32} /></span><h2 className="mt-5 text-xl font-bold">No favorite articles yet</h2><Link href="/articles" className="mt-6 rounded-lg bg-primary px-5 py-3 font-bold text-white">Browse articles</Link></div>}
  </main>;
}
