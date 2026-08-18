"use client";

import Link from "next/link";
import { ArrowRight, Clock, Heart, Translate } from "@phosphor-icons/react";
import type { Article } from "@/lib/data";
import { useApp } from "./app-provider";

export function ArticleCard({ article }: { article: Article }) {
  const { favorites, toggleFavorite } = useApp();
  const saved = favorites.includes(article.id);
  return (
    <article className="card group overflow-hidden transition hover:-translate-y-1 hover:shadow-xl">
      <div className={`relative h-40 bg-gradient-to-br ${article.accent}`}>
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_75%_30%,rgba(255,255,255,.45),transparent_22%),linear-gradient(115deg,transparent_30%,rgba(255,255,255,.16)_30%,rgba(255,255,255,.16)_32%,transparent_32%)]" />
        <div className="absolute bottom-4 left-4 flex items-center gap-2 rounded-full bg-white/90 px-3 py-1 text-xs font-bold text-navy"><Translate size={14} /> EN <ArrowRight size={12} /> VI</div>
      </div>
      <div className="p-5">
        <div className="flex items-start justify-between gap-3"><span className="eyebrow text-cyan">{article.category}</span><button onClick={() => toggleFavorite(article.id)} className="focus-ring -mt-2 rounded-full p-2 text-primary hover:bg-blue-50" aria-label={saved ? "Remove from favorites" : "Add to favorites"}><Heart size={21} weight={saved ? "fill" : "regular"} /></button></div>
        <h3 className="mt-3 min-h-14 text-lg font-bold leading-7 text-ink">{article.title}</h3>
        <p className="mt-3 line-clamp-3 text-sm leading-6 text-muted">{article.summary}</p>
        <div className="mt-5 flex items-center justify-between border-t border-line pt-4"><span className="flex items-center gap-1.5 text-xs font-semibold text-muted"><Clock size={16} /> {article.readTime} read</span><Link href="/translate/progress" className="focus-ring rounded text-sm font-bold text-primary hover:text-navy">Translate →</Link></div>
      </div>
    </article>
  );
}
