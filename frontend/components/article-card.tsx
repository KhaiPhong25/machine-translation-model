"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Clock, Heart, Translate } from "@phosphor-icons/react";
import { ApiError, favoritesApi, type ArticleListItem } from "@/lib/api-client";
import { useApp } from "./app-provider";

export function ArticleCard({ article, onSavedChange }: { article: ArticleListItem; onSavedChange?: (saved: boolean) => void }) {
  const { isFavorite, saveFavorite, removeFavorite } = useApp();
  const router = useRouter();
  const [saved, setSaved] = useState(article.is_favorite || isFavorite(article.id));

  useEffect(() => {
    setSaved(article.is_favorite || isFavorite(article.id));
  }, [article.id, article.is_favorite, isFavorite]);
  const category = article.category?.name ?? "General Health";
  const summary = article.abstract_en ?? "No abstract is available.";
  const source = article.source_name ?? "Medical source";
  const date = article.publication_date
    ? new Intl.DateTimeFormat("en", { month: "short", day: "numeric", year: "numeric" }).format(new Date(`${article.publication_date}T00:00:00`))
    : "Publication date unavailable";

  async function toggleSavedArticle() {
    try {
      if (saved) await favoritesApi.unsave(article.id);
      else await favoritesApi.save(article.id);
      if (saved) removeFavorite(article.id);
      else saveFavorite(article);
      setSaved(!saved);
      onSavedChange?.(!saved);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) router.push("/auth");
    }
  }

  return (
    <article className="card group overflow-hidden transition hover:-translate-y-1 hover:shadow-xl">
      <div className="relative h-40 bg-gradient-to-br from-blue-700 via-blue-500 to-cyan-400">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_75%_30%,rgba(255,255,255,.45),transparent_22%),linear-gradient(115deg,transparent_30%,rgba(255,255,255,.16)_30%,rgba(255,255,255,.16)_32%,transparent_32%)]" />
        <div className="absolute bottom-4 left-4 flex items-center gap-2 rounded-full bg-white/90 px-3 py-1 text-xs font-bold text-navy"><Translate size={14} /> EN <ArrowRight size={12} /> VI</div>
      </div>
      <div className="p-5">
        <div className="flex items-start justify-between gap-3"><span className="eyebrow text-cyan">{category}</span><button onClick={toggleSavedArticle} className="focus-ring -mt-2 rounded-full p-2 text-primary hover:bg-blue-50" aria-label={saved ? "Remove from favorites" : "Add to favorites"}><Heart size={21} weight={saved ? "fill" : "regular"} /></button></div>
        <h3 className="mt-3 min-h-14 text-lg font-bold leading-7 text-ink">{article.title}</h3>
        <p className="mt-3 line-clamp-3 text-sm leading-6 text-muted">{summary}</p>
        <div className="mt-5 flex items-center justify-between border-t border-line pt-4"><span className="flex items-center gap-1.5 text-xs font-semibold text-muted"><Clock size={16} /> {date} · {source}</span><Link href={`/articles/${article.id}`} className="focus-ring rounded text-sm font-bold text-primary hover:text-navy">View details →</Link></div>
      </div>
    </article>
  );
}
