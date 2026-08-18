"use client";

import { FormEvent, useState } from "react";
import { Check, Heart, LockKey, PencilSimple, Translate, UserCircle } from "@phosphor-icons/react";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { useApp } from "@/components/app-provider";

export default function ProfilePage() {
  const { profileName, setProfileName, favorites } = useApp();
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(profileName);
  function save(event: FormEvent) { event.preventDefault(); setProfileName(draft.trim() || profileName); setEditing(false); }
  return <><SiteHeader /><main className="page-shell py-12"><div className="mx-auto max-w-4xl">
    <div className="card overflow-hidden">
      <div className="h-36 bg-gradient-to-r from-[#06378a] via-primary to-cyan" />
      <div className="px-6 pb-8 sm:px-10"><div className="-mt-14 flex flex-col items-start justify-between gap-5 sm:flex-row sm:items-end"><div className="flex items-end gap-5"><div className="grid size-28 place-items-center rounded-2xl border-4 border-white bg-blue-50 text-primary shadow-card"><UserCircle size={78} weight="duotone" /></div><div className="pb-1"><h1 className="text-2xl font-bold">{profileName}</h1><p className="mt-1 text-sm text-muted">sarah.jenkins@meditranslate.app</p></div></div><button onClick={() => setEditing(true)} className="focus-ring flex items-center gap-2 rounded-lg border border-line px-4 py-2.5 text-sm font-bold text-primary hover:bg-blue-50"><PencilSimple /> Edit profile</button></div></div>
    </div>
    {editing && <form onSubmit={save} className="card mt-6 flex flex-col gap-4 p-6 sm:flex-row sm:items-end"><label className="flex-1"><span className="mb-2 block text-sm font-bold">Display name</span><input autoFocus value={draft} onChange={(event) => setDraft(event.target.value)} className="focus-ring w-full rounded-lg border border-line px-4 py-3" /></label><button className="focus-ring flex items-center justify-center gap-2 rounded-lg bg-primary px-5 py-3 font-bold text-white"><Check /> Save</button><button type="button" onClick={() => setEditing(false)} className="px-4 py-3 font-bold text-muted">Cancel</button></form>}
    <h2 className="mt-10 text-xl font-bold">Account statistics</h2><div className="mt-4 grid gap-5 sm:grid-cols-2"><div className="card flex items-center gap-5 p-6"><span className="grid size-12 place-items-center rounded-xl bg-rose-50 text-rose-600"><Heart size={25} weight="fill" /></span><div><strong className="text-2xl">{favorites.length}</strong><p className="text-sm text-muted">Favorite articles</p></div></div><div className="card flex items-center gap-5 p-6"><span className="grid size-12 place-items-center rounded-xl bg-blue-50 text-primary"><Translate size={25} /></span><div><strong className="text-2xl">8</strong><p className="text-sm text-muted">Translated articles</p></div></div></div>
    <div className="card mt-6 flex items-center justify-between p-6"><div className="flex items-center gap-4"><LockKey size={24} className="text-primary" /><div><h3 className="font-bold">Password & security</h3><p className="mt-1 text-sm text-muted">Update your password and account security.</p></div></div><button className="font-bold text-primary">Change password</button></div>
  </div></main><SiteFooter /></>;
}
