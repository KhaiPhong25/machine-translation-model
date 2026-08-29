"use client";

import React, { useEffect, useState } from "react";
import { ClockCounterClockwise, FileText, WarningCircle } from "@phosphor-icons/react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ApiError, translationsApi, type TranslationHistoryItem } from "@/lib/api-client";

export default function HistoryPage() {
  const [items, setItems] = useState<TranslationHistoryItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  useEffect(() => {
    void translationsApi.list().then((response) => setItems(response.items)).catch((requestError) => {
      if (requestError instanceof ApiError && requestError.status === 401) {
        router.replace("/auth");
        return;
      }
      setError(requestError instanceof ApiError ? requestError.message : "Unable to load history.");
    });
  }, [router]);

  return <main className="page-shell py-12"><div><p className="eyebrow text-primary">My library</p><h1 className="mt-2 text-3xl font-bold">Translation history</h1><p className="mt-2 text-muted">Your completed translations, newest first.</p></div>
    {error ? <div className="card mt-8 px-6 py-16 text-center"><WarningCircle className="mx-auto text-amber-600" size={32} /><p className="mt-4 text-muted">{error}</p></div> : items === null ? <p className="mt-8 text-muted">Loading translation history…</p> : items.length === 0 ? <div className="card mt-8 flex flex-col items-center px-6 py-16 text-center"><span className="grid size-16 place-items-center rounded-full bg-blue-50 text-primary"><ClockCounterClockwise size={32} /></span><h2 className="mt-5 text-xl font-bold">No translation records yet</h2><p className="mt-2 max-w-md text-muted">Translate an article to add it to your history.</p><Link href="/#articles" className="mt-6 rounded-lg bg-primary px-5 py-3 font-bold text-white">Browse articles</Link></div> : <div className="mt-8 grid gap-4">{items.map((translation) => <Link key={translation.id} href={`/translate/result?translation_id=${translation.id}`} className="card block p-6 transition hover:border-primary/40 hover:shadow-md"><div className="flex items-start gap-4"><FileText className="mt-1 shrink-0 text-primary" size={24} /><div><h2 className="font-bold">{translation.article_title}</h2><p className="mt-1 line-clamp-2 text-sm text-muted">{translation.translated_text_vi}</p><p className="mt-3 text-xs text-muted">{new Date(translation.created_at).toLocaleString()} · {translation.model_id}</p></div></div></Link>)}</div>}
  </main>;
}
