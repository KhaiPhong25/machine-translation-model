"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, CalendarBlank, FileText, Globe, Translate, UserCircle, WarningCircle } from "@phosphor-icons/react";
import { ApiError, articlesApi, type ArticleDetail } from "@/lib/api-client";

function formatPublicationDate(publicationDate: string | null): string {
  if (!publicationDate) return "Publication date unavailable";
  return new Intl.DateTimeFormat("en", { month: "long", day: "numeric", year: "numeric" }).format(
    new Date(`${publicationDate}T00:00:00`),
  );
}

export default function ArticleDetailPage() {
  const { articleId } = useParams<{ articleId: string }>();
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!articleId) return;
    void articlesApi.get(articleId).then(setArticle).catch((requestError: unknown) => {
      setError(requestError instanceof ApiError ? requestError.message : "Unable to load the article.");
    });
  }, [articleId]);

  if (error) {
    return <main className="page-shell py-12"><div className="card mx-auto max-w-3xl p-12 text-center"><WarningCircle className="mx-auto text-amber-600" size={44} /><h1 className="mt-4 text-2xl font-bold">Article unavailable</h1><p className="mt-2 text-muted">{error}</p><Link href="/articles" className="mt-6 inline-flex items-center gap-2 font-bold text-primary"><ArrowLeft /> Back to articles</Link></div></main>;
  }

  if (!article) {
    return <main className="page-shell py-12"><div className="card mx-auto max-w-3xl p-12 text-center text-muted">Loading article…</div></main>;
  }

  const authors = article.authors.map((author) => author.display_name).join(", ") || "Author unavailable";
  const category = article.category?.name ?? "General Health";

  return <main className="page-shell py-10"><Link href="/articles" className="focus-ring inline-flex items-center gap-2 rounded font-bold text-primary hover:text-navy"><ArrowLeft /> Back to articles</Link>
    <article className="card mx-auto mt-6 max-w-4xl overflow-hidden">
      <header className="bg-gradient-to-r from-navy to-primary px-7 py-9 text-white sm:px-10"><p className="eyebrow !text-cyan-100">{category}</p><h1 className="mt-3 text-3xl font-bold leading-tight sm:text-4xl">{article.title}</h1><div className="mt-6 flex flex-wrap gap-x-6 gap-y-3 text-sm text-blue-100"><span className="flex items-center gap-2"><UserCircle size={19} /> {authors}</span><span className="flex items-center gap-2"><CalendarBlank size={19} /> {formatPublicationDate(article.publication_date)}</span></div></header>
      <div className="p-7 sm:p-10"><div className="flex flex-col justify-between gap-5 border-b border-line pb-7 sm:flex-row sm:items-center"><div><p className="text-sm font-semibold text-muted">{article.source_name ?? "Medical source"}</p>{article.doi && <p className="mt-1 text-sm text-muted">DOI: {article.doi}</p>}</div><div className="flex flex-wrap gap-3"><Link href={`/translate/progress?article_id=${article.id}`} className="focus-ring inline-flex items-center justify-center gap-2 rounded-lg bg-primary px-5 py-3 font-bold text-white hover:bg-navy"><Translate size={20} /> Translate article</Link>{article.source_url && <a href={article.source_url} target="_blank" rel="noreferrer" className="focus-ring inline-flex items-center justify-center gap-2 rounded-lg border border-line px-5 py-3 font-bold text-primary hover:bg-blue-50"><Globe size={20} /> Source</a>}</div></div>
        {article.abstract_en && <section className="mt-8 rounded-xl bg-blue-50 p-6"><h2 className="text-lg font-bold text-navy">Abstract</h2><p className="mt-3 leading-7 text-slate-700">{article.abstract_en}</p></section>}
        <section className="mt-9"><div className="flex items-center gap-2"><FileText className="text-primary" size={23} /><h2 className="text-xl font-bold">Full article</h2></div><div className="mt-5 whitespace-pre-wrap break-words leading-8 text-slate-700">{article.content_en}</div></section>
      </div>
    </article>
  </main>;
}
