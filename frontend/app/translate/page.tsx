"use client";

import React, { useEffect, useState } from "react";
import { ArrowRight, Check, Copy, DownloadSimple, Sparkle, Translate as TranslateIcon, WarningCircle } from "@phosphor-icons/react";
import { ApiError, articlesApi, translationsApi, type ArticleDetail } from "@/lib/api-client";

const MAX_TEXT_LENGTH = 100_000;

export default function TranslatePage() {
  const [source, setSource] = useState("");
  const [result, setResult] = useState("");
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [loadingArticle, setLoadingArticle] = useState(false);
  const [translating, setTranslating] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [metadata, setMetadata] = useState<string | null>(null);
  const [translationId, setTranslationId] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    const articleId = new URLSearchParams(window.location.search).get("article_id");
    if (!articleId) return;
    setLoadingArticle(true);
    void articlesApi.get(articleId).then((loadedArticle) => {
      setArticle(loadedArticle);
      setSource(loadedArticle.content_en);
    }).catch((requestError: unknown) => {
      setError(requestError instanceof ApiError ? requestError.message : "Unable to load the article.");
    }).finally(() => setLoadingArticle(false));
  }, []);

  async function translate() {
    const text = source.trim();
    if (!text || translating) return;
    setTranslating(true);
    setError(null);
    setResult("");
    setMetadata(null);
    setTranslationId(null);
    const startedAt = performance.now();
    try {
      const response = article && text === article.content_en.trim()
        ? await translationsApi.translate(article.id)
        : await translationsApi.translateText(text);
      setResult(response.translated_text_vi);
      setTranslationId(
        "id" in response && typeof response.id === "string" ? response.id : null,
      );
      setMetadata(`${response.chunks_translated} chunk${response.chunks_translated === 1 ? "" : "s"} · ${Math.round(performance.now() - startedAt)} ms · ${response.model_id}`);
    } catch (requestError) {
      setError(requestError instanceof ApiError && requestError.status === 401
        ? "Please log in before translating text."
        : requestError instanceof ApiError ? requestError.message : "Unable to translate this text.");
    } finally {
      setTranslating(false);
    }
  }

  async function copyResult() {
    if (!result) return;
    await navigator.clipboard.writeText(result);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  }

  async function exportPdf() {
    if (!translationId || exporting) return;
    setExporting(true);
    setError(null);
    try {
      const blob = await translationsApi.exportPdf(translationId);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `translation-${translationId}.pdf`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (requestError) {
      setError(requestError instanceof ApiError ? requestError.message : "Unable to export the PDF.");
    } finally {
      setExporting(false);
    }
  }

  return <main className="min-h-[calc(100vh-72px)] bg-[radial-gradient(circle_at_10%_10%,#e8f1ff_0,transparent_30%),radial-gradient(circle_at_90%_20%,#e5fbfa_0,transparent_28%)] py-10">
    <div className="page-shell">
      <header className="mx-auto mb-8 max-w-3xl text-center fade-up">
        <div className="mx-auto grid size-12 place-items-center rounded-2xl bg-primary text-white shadow-card"><TranslateIcon size={25} weight="bold" /></div>
        <p className="eyebrow mt-4 text-primary">Medical English → Vietnamese</p>
        <h1 className="mt-2 text-3xl font-bold text-ink sm:text-4xl">Translate medical text</h1>
        <p className="mt-3 text-muted">Paste English text, or open an article to translate it in the same workspace.</p>
        {article && <p className="mt-3 text-sm font-semibold text-primary">Article: {article.title}</p>}
      </header>
      <section className="card mx-auto max-w-6xl overflow-hidden fade-up">
        <div className="grid min-h-[440px] lg:grid-cols-[1fr_72px_1fr]">
          <div className="flex min-w-0 flex-col">
            <div className="flex items-center justify-between border-b border-line px-5 py-4"><span className="font-bold">🇬🇧 English</span><span className="text-xs tabular-nums text-muted">{source.length.toLocaleString()} / {MAX_TEXT_LENGTH.toLocaleString()}</span></div>
            <textarea value={source} maxLength={MAX_TEXT_LENGTH} disabled={loadingArticle} onChange={(event) => { setSource(event.target.value); setError(null); }} onKeyDown={(event) => { if ((event.ctrlKey || event.metaKey) && event.key === "Enter") { event.preventDefault(); void translate(); } }} className="min-h-[330px] flex-1 resize-none bg-white p-5 leading-7 text-slate-700 outline-none placeholder:text-slate-400 disabled:bg-slate-50" placeholder={loadingArticle ? "Loading article…" : "Enter English medical text here…"} aria-label="English source text" />
            <div className="border-t border-line px-5 py-3 text-xs text-muted">Ctrl/⌘ + Enter to translate</div>
          </div>
          <div className="grid place-items-center border-y border-line bg-slate-50 py-3 lg:border-x lg:border-y-0"><span className="grid size-10 place-items-center rounded-full bg-white text-primary shadow-card"><ArrowRight size={20} weight="bold" className="rotate-90 lg:rotate-0" /></span></div>
          <div className="flex min-w-0 flex-col bg-slate-50/60">
            <div className="flex items-center justify-between border-b border-line px-5 py-4"><span className="font-bold">🇻🇳 Vietnamese</span><div className="flex items-center gap-1">{translationId && <button type="button" onClick={() => void exportPdf()} disabled={exporting} className="focus-ring inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-bold text-primary disabled:opacity-50"><DownloadSimple size={18} /> {exporting ? "Exporting…" : "Export PDF"}</button>}<button type="button" onClick={() => void copyResult()} disabled={!result} className="focus-ring inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-bold text-primary disabled:opacity-30">{copied ? <Check size={18} /> : <Copy size={18} />} {copied ? "Copied" : "Copy"}</button></div></div>
            <div className="min-h-[330px] flex-1 whitespace-pre-wrap p-5 leading-7 text-slate-700">{translating ? <span className="inline-flex items-center gap-2 text-muted"><Sparkle className="animate-pulse text-primary" /> Translating…</span> : result || <span className="text-slate-400">Your Vietnamese translation will appear here…</span>}</div>
            <div className="min-h-11 border-t border-line px-5 py-3 text-xs text-muted">{metadata ?? "Ready for translation"}</div>
          </div>
        </div>
        {error && <div role="alert" className="flex items-center gap-2 border-t border-rose-200 bg-rose-50 px-5 py-3 text-sm font-semibold text-rose-700"><WarningCircle size={20} /> {error}</div>}
        <div className="flex justify-center border-t border-line bg-white px-5 py-5"><button type="button" onClick={() => void translate()} disabled={!source.trim() || translating || loadingArticle} className="focus-ring inline-flex min-w-52 items-center justify-center gap-2 rounded-xl bg-primary px-7 py-3.5 font-bold text-white shadow-card transition hover:bg-navy disabled:cursor-not-allowed disabled:opacity-50"><TranslateIcon size={21} weight="bold" /> {translating ? "Translating…" : "Translate to Vietnamese"}</button></div>
      </section>
    </div>
  </main>;
}
