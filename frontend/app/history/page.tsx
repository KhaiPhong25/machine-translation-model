"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { CalendarBlank, CheckCircle, MagnifyingGlass, FilePdf, Trash } from "@phosphor-icons/react";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";

const initialHistory = [
  { id: 1, category: "Oncology", date: "Oct 24, 2024", title: "Efficacy of Novel Checkpoint Inhibitors in Advanced Melanoma" },
  { id: 2, category: "Cardiology", date: "Oct 18, 2024", title: "Long-term Outcomes of Transcatheter Aortic Valve Replacement" },
  { id: 3, category: "Neurology", date: "Sep 30, 2024", title: "Cognitive Decline Markers in Early-Onset Alzheimer’s Disease" }
];

export default function HistoryPage() {
  const [items, setItems] = useState(initialHistory); const [query, setQuery] = useState(""); const [newest, setNewest] = useState(true);
  const visible = useMemo(() => items.filter((item) => item.title.toLowerCase().includes(query.toLowerCase())).sort((a, b) => newest ? a.id - b.id : b.id - a.id), [items, query, newest]);
  return <><SiteHeader action /><main className="page-shell py-12"><div><p className="eyebrow text-primary">My library</p><h1 className="mt-2 text-3xl font-bold">Translation history</h1><p className="mt-2 text-muted">Review and manage your previously translated medical articles.</p></div>
    <div className="mt-8 flex flex-col gap-3 sm:flex-row"><label className="flex flex-1 items-center gap-3 rounded-lg border border-line bg-white px-4 py-3"><MagnifyingGlass className="text-muted" /><input value={query} onChange={(event) => setQuery(event.target.value)} className="w-full outline-none" placeholder="Search by article title" /></label><select value={newest ? "new" : "old"} onChange={(event) => setNewest(event.target.value === "new")} className="focus-ring rounded-lg border border-line bg-white px-4 py-3 font-semibold"><option value="new">Newest first</option><option value="old">Oldest first</option></select></div>
    <div className="mt-6 space-y-4">{visible.map((item) => <article key={item.id} className="card flex flex-col gap-5 p-5 md:flex-row md:items-center"><div className="grid size-14 shrink-0 place-items-center rounded-xl bg-blue-50 font-bold text-primary">EN<br /><span className="text-[10px] text-cyan">→ VI</span></div><div className="min-w-0 flex-1"><div className="flex flex-wrap items-center gap-3"><span className="eyebrow text-primary">{item.category}</span><span className="flex items-center gap-1 text-xs text-muted"><CalendarBlank /> {item.date}</span></div><h2 className="mt-2 font-bold leading-6">{item.title}</h2><span className="mt-2 flex items-center gap-1 text-xs font-semibold text-emerald-700"><CheckCircle weight="fill" /> Completed</span></div><div className="flex items-center gap-2"><Link href="/translate/result" className="focus-ring rounded-lg bg-primary px-4 py-2.5 text-sm font-bold text-white">View translation</Link><button className="focus-ring rounded-lg border border-line p-2.5 text-muted hover:text-primary" aria-label="Export PDF"><FilePdf size={20} /></button><button onClick={() => setItems(items.filter((entry) => entry.id !== item.id))} className="focus-ring rounded-lg border border-line p-2.5 text-muted hover:text-red-600" aria-label="Delete history item"><Trash size={20} /></button></div></article>)}{!visible.length && <div className="card p-12 text-center text-muted">No translation records found.</div>}</div>
  </main><SiteFooter /></>;
}
