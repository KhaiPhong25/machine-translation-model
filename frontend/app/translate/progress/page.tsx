"use client";

import React, { useEffect, useState } from "react";
import { FileText, WarningCircle } from "@phosphor-icons/react";
import { useRouter } from "next/navigation";
import { ApiError, articlesApi, translationsApi, type ArticleDetail } from "@/lib/api-client";

export default function TranslationProgressPage() {
  const [articleId, setArticleId] = useState<string | null | undefined>(undefined);
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  useEffect(() => {
    setArticleId(new URLSearchParams(window.location.search).get("article_id"));
  }, []);

  useEffect(() => {
    if (articleId === undefined) return;
    if (!articleId) {
      setError("Choose an article before starting a translation.");
      return;
    }
    void (async () => {
      try {
        const selectedArticle = await articlesApi.get(articleId);
        setArticle(selectedArticle);
        const translation = await translationsApi.translate(articleId);
        router.replace(`/translate/result?translation_id=${translation.id}`);
      } catch (requestError) {
        if (requestError instanceof ApiError && requestError.status === 401) router.replace("/auth");
        else setError(requestError instanceof ApiError ? requestError.message : "Unable to translate the article.");
      }
    })();
  }, [articleId, router]);

  return <main className="page-shell grid min-h-[calc(100vh-72px)] place-items-center py-12"><section className="card w-full max-w-3xl overflow-hidden fade-up"><div className="bg-gradient-to-r from-navy to-primary px-7 py-8 text-white sm:px-10"><p className="eyebrow !text-blue-100">English → Vietnamese</p><h1 className="mt-3 text-2xl font-bold">Translation</h1><p className="mt-2 text-blue-100">{article?.title ?? "Preparing article…"}</p></div><div className="p-7 text-center sm:p-10">{error ? <><WarningCircle className="mx-auto text-amber-600" size={44} /><h2 className="mt-4 text-xl font-bold">Translation cannot start</h2><p className="mt-2 text-muted">{error}</p></> : <><FileText className="mx-auto animate-pulse text-primary" size={44} /><h2 className="mt-4 text-xl font-bold">Translating article…</h2><p className="mt-2 text-muted">The medical translation model is processing the article securely.</p></>}</div></section></main>;
}
