"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { Heart, MagnifyingGlass } from "@phosphor-icons/react";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { ArticleCard } from "@/components/article-card";
import { useApp } from "@/components/app-provider";
import { articles } from "@/lib/data";

export default function FavoritesPage() {
  const { favorites } = useApp(); const [query, setQuery] = useState("");
  const saved = useMemo(() => articles.filter((item) => favorites.includes(item.id) && item.title.toLowerCase().includes(query.toLowerCase())), [favorites, query]);
  return <><SiteHeader action /><main className="page-shell py-12"><div className="flex flex-col justify-between gap-6 sm:flex-row sm:items-end"><div><p className="eyebrow text-primary">My library</p><h1 className="mt-2 text-3xl font-bold">Favorite articles</h1><p className="mt-2 text-muted">Quick access to medical literature you saved.</p></div><label className="flex items-center gap-2 rounded-lg border border-line bg-white px-4 py-3 shadow-sm"><MagnifyingGlass className="text-muted" /><input value={query} onChange={(event) => setQuery(event.target.value)} className="w-56 outline-none" placeholder="Search favorites" /></label></div>
    {saved.length ? <div className="mt-9 grid gap-6 md:grid-cols-2 lg:grid-cols-3">{saved.map((article) => <ArticleCard key={article.id} article={article} />)}</div> : <div className="card mt-9 flex flex-col items-center px-6 py-16 text-center"><span className="grid size-16 place-items-center rounded-full bg-rose-50 text-rose-500"><Heart size={32} /></span><h2 className="mt-5 text-xl font-bold">No favorite articles yet</h2><p className="mt-2 max-w-md text-muted">Browse the library and select the heart icon to save articles for quick access.</p><Link href="/" className="mt-6 rounded-lg bg-primary px-5 py-3 font-bold text-white">Browse articles</Link></div>}
  </main><SiteFooter /></>;
}
