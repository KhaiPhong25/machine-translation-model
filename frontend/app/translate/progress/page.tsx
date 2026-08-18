"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Check, CirclesFour, FileText, Sparkle, Translate } from "@phosphor-icons/react";
import { SiteHeader } from "@/components/site-header";

const stages = [
  { at: 0, label: "Preparing article", note: "Validating and segmenting source content", icon: FileText },
  { at: 30, label: "Analyzing terminology", note: "Identifying medical terms and abbreviations", icon: CirclesFour },
  { at: 58, label: "Translating content", note: "Processing 8 structured article segments", icon: Translate },
  { at: 88, label: "Final quality pass", note: "Reassembling content and preserving layout", icon: Sparkle }
];

export default function TranslationProgressPage() {
  const [progress, setProgress] = useState(12); const router = useRouter();
  useEffect(() => { const timer = window.setInterval(() => setProgress((current) => current >= 100 ? 100 : Math.min(100, current + 4)), 180); return () => clearInterval(timer); }, []);
  useEffect(() => { if (progress === 100) { const timer = window.setTimeout(() => router.push("/translate/result"), 550); return () => clearTimeout(timer); } }, [progress, router]);
  const active = [...stages].reverse().find((stage) => progress >= stage.at) ?? stages[0];
  return <><SiteHeader /><main className="page-shell grid min-h-[calc(100vh-72px)] place-items-center py-12"><section className="card w-full max-w-3xl overflow-hidden fade-up"><div className="bg-gradient-to-r from-navy to-primary px-7 py-8 text-white sm:px-10"><p className="eyebrow !text-blue-100">English → Vietnamese</p><h1 className="mt-3 text-2xl font-bold">Translating medical article</h1><p className="mt-2 text-blue-100">Efficacy of Novel Therapeutics in Oncology</p></div><div className="p-7 sm:p-10"><div className="flex items-end justify-between"><div><p className="text-sm font-bold text-primary">{active.label}</p><p className="mt-1 text-sm text-muted">{active.note}</p></div><strong className="text-3xl text-primary">{progress}%</strong></div><div className="mt-5 h-2 overflow-hidden rounded-full bg-blue-100"><div className="h-full rounded-full bg-gradient-to-r from-primary to-cyan transition-all" style={{ width: `${progress}%` }} /></div><div className="mt-10 grid gap-6 sm:grid-cols-4">{stages.map(({ at, label, icon: Icon }) => { const done = progress > at + 25; const current = active.at === at; return <div key={label} className="text-center"><span className={`mx-auto grid size-12 place-items-center rounded-full border-2 ${done ? "border-emerald-500 bg-emerald-50 text-emerald-600" : current ? "border-primary bg-blue-50 text-primary" : "border-line text-slate-400"}`}>{done ? <Check weight="bold" /> : <Icon />}</span><p className={`mt-3 text-xs font-bold ${current ? "text-primary" : "text-muted"}`}>{label}</p></div>; })}</div><div className="mt-10 rounded-lg border border-blue-100 bg-blue-50 p-4 text-center text-sm text-blue-800">Please keep this tab open. Long articles are securely processed in segments so no content is omitted.</div></div></section></main></>;
}
