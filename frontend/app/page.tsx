"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, MagnifyingGlass, ShieldCheck, Sparkle } from "@phosphor-icons/react";
import { ArticleCard } from "@/components/article-card";
import { ApiError, articlesApi, type ArticleListItem } from "@/lib/api-client";

export default function HomePage() {
  const [query, setQuery] = useState("");
  const [articles, setArticles] = useState<ArticleListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadArticles = useCallback(async (searchQuery = "") => {
    setLoading(true);
    setError(null);
    try {
      const response = await articlesApi.list({ q: searchQuery || undefined, page_size: 12 });
      setArticles(response.items);
    } catch (requestError) {
      setArticles([]);
      setError(requestError instanceof ApiError ? requestError.message : "Unable to load articles.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void loadArticles(); }, [loadArticles]);
  return <main>
      <section className="relative overflow-hidden bg-[linear-gradient(115deg,#eef5ff_0%,#f8fbff_55%,#e8fbfb_100%)]">
        <div className="absolute -right-32 -top-44 size-[520px] rounded-full border-[80px] border-white/45" />
        <div className="page-shell relative grid min-h-[470px] items-center gap-10 py-16 lg:grid-cols-[1.1fr_.9fr]">
          <div className="fade-up max-w-3xl">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-blue-200 bg-white/70 px-3 py-1.5 text-xs font-bold text-primary"><Sparkle weight="fill" /> AI-POWERED MEDICAL TRANSLATION</div>
            <h1 className="max-w-3xl text-4xl font-bold leading-tight tracking-tight text-ink sm:text-5xl lg:text-6xl">Medical knowledge,<br /><span className="text-primary">without language barriers.</span></h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-muted">Access globally sourced medical literature and translate complex English research into clear Vietnamese in moments.</p>
            <label className="mt-8 flex max-w-xl items-center gap-3 rounded-xl border border-line bg-white p-2 shadow-card">
              <MagnifyingGlass className="ml-3 text-muted" size={22} />
              <input value={query} onChange={(event) => setQuery(event.target.value)} className="min-w-0 flex-1 border-0 bg-transparent px-1 py-2 outline-none" placeholder="Search articles, topics, or journals" aria-label="Search medical articles" />
              <button type="button" onClick={() => void loadArticles(query.trim())} className="focus-ring rounded-lg bg-primary px-5 py-3 text-sm font-bold text-white">Search</button>
            </label>
          </div>
          <div className="relative mx-auto hidden aspect-square w-full max-w-[390px] lg:block">
            <div className="absolute inset-6 rounded-[40%_60%_54%_46%] bg-gradient-to-br from-primary to-cyan opacity-90 rotate-6" />
            <div className="absolute inset-16 grid place-items-center rounded-3xl border border-white/50 bg-white/90 shadow-modal backdrop-blur rotate-[-3deg]"><ShieldCheck size={120} weight="duotone" className="text-primary" /><div className="absolute bottom-8 rounded-full bg-emerald-50 px-4 py-2 text-sm font-bold text-emerald-700">Clinically focused</div></div>
          </div>
        </div>
      </section>
      <section id="articles" className="page-shell py-16">
        <div className="mb-8 flex items-end justify-between"><div><p className="eyebrow text-primary">Curated library</p><h2 className="mt-2 text-3xl font-bold">Featured research</h2></div><Link href="/articles" className="hidden items-center gap-2 text-sm font-bold text-primary sm:flex">View all <ArrowRight /></Link></div>
        {loading ? <div className="card p-12 text-center text-muted">Loading articles…</div> : error ? <div className="card p-12 text-center text-rose-600">{error}</div> : articles.length ? <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">{articles.slice(0, 3).map((article) => <ArticleCard key={article.id} article={article} />)}</div> : <div className="card p-12 text-center text-muted">No articles match “{query}”.</div>}
      </section>
    </main>;
}
