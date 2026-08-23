"use client";

import React, { useEffect, useState } from "react";
import { DownloadSimple, FileText, WarningCircle } from "@phosphor-icons/react";
import { ApiError, translationsApi, type Translation } from "@/lib/api-client";

export default function TranslationResultPage() {
  const [translationId, setTranslationId] = useState<string | null | undefined>(undefined);
  const [translation, setTranslation] = useState<Translation | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);

  useEffect(() => { setTranslationId(new URLSearchParams(window.location.search).get("translation_id")); }, []);
  useEffect(() => {
    if (translationId === undefined) return;
    if (!translationId) { setError("No translation was selected."); return; }
    void translationsApi.get(translationId).then(setTranslation).catch((requestError: unknown) => {
      setError(requestError instanceof ApiError ? requestError.message : "Unable to load the translation.");
    });
  }, [translationId]);

  async function exportPdf() {
    if (!translation) return;
    setExporting(true);
    try {
      const blob = await translationsApi.exportPdf(translation.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `translation-${translation.id}.pdf`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (requestError) {
      setError(requestError instanceof ApiError ? requestError.message : "Unable to export the PDF.");
    } finally { setExporting(false); }
  }

  return <main className="page-shell py-10"><section className="card mx-auto max-w-4xl overflow-hidden"><div className="bg-gradient-to-r from-navy to-primary px-7 py-8 text-white sm:px-10"><p className="eyebrow !text-blue-100">English → Vietnamese</p><h1 className="mt-3 text-2xl font-bold">Translation result</h1><p className="mt-2 text-blue-100">{translation?.article_title ?? "Loading translation…"}</p></div><div className="p-7 sm:p-10">{error ? <div className="text-center"><WarningCircle className="mx-auto text-amber-600" size={44} /><h2 className="mt-4 text-xl font-bold">Translation result unavailable</h2><p className="mt-2 text-muted">{error}</p></div> : translation ? <><div className="flex justify-end"><button onClick={() => void exportPdf()} disabled={exporting} className="focus-ring inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-3 font-bold text-white disabled:opacity-60"><DownloadSimple size={20} /> {exporting ? "Preparing PDF…" : "Export PDF"}</button></div><article className="mt-8"><div className="flex items-center gap-2"><FileText className="text-primary" /><h2 className="text-xl font-bold">Vietnamese translation</h2></div><p className="mt-4 whitespace-pre-wrap leading-8 text-slate-700">{translation.translated_text_vi}</p></article><article className="mt-10 border-t border-line pt-8"><div className="flex items-center gap-2"><FileText className="text-primary" /><h2 className="text-xl font-bold">Original English article</h2></div><p className="mt-4 whitespace-pre-wrap leading-8 text-slate-700">{translation.original_text_en}</p></article></> : <p className="text-center text-muted">Loading translation…</p>}</div></section></main>;
}
