"use client";

import React from "react";
import { Heart, LockKey, SignOut, UserCircle } from "@phosphor-icons/react";
import { useRouter } from "next/navigation";
import { useApp } from "@/components/app-provider";
import { authApi } from "@/lib/api-client";

export default function ProfilePage() {
  const { authenticated, favoriteArticles } = useApp();
  const router = useRouter();

  async function logout() {
    if (!window.confirm("Are you sure you want to log out?")) return;
    try {
      await authApi.logout();
    } finally {
      router.push("/auth");
    }
  }
  return <main className="page-shell py-12"><div className="mx-auto max-w-4xl">
    <div className="card overflow-hidden">
      <div className="h-36 bg-gradient-to-r from-[#06378a] via-primary to-cyan" />
      <div className="px-6 pb-8 sm:px-10"><div className="-mt-14 flex items-end gap-5"><div className="grid size-28 place-items-center rounded-2xl border-4 border-white bg-blue-50 text-primary shadow-card"><UserCircle size={78} weight="duotone" /></div><div className="pb-1"><h1 className="text-2xl font-bold">{authenticated ? "Your account" : "Guest account"}</h1><p className="mt-1 text-sm text-muted">Profile details are available after the profile API is connected.</p></div></div></div>
    </div>
    <h2 className="mt-10 text-xl font-bold">Account statistics</h2><div className="mt-4"><div className="card flex items-center gap-5 p-6"><span className="grid size-12 place-items-center rounded-xl bg-rose-50 text-rose-600"><Heart size={25} weight="fill" /></span><div><strong className="text-2xl">{favoriteArticles.length}</strong><p className="text-sm text-muted">Favorite articles in this session</p></div></div></div>
    <div className="card mt-6 flex items-center gap-4 p-6"><LockKey size={24} className="text-primary" /><div><h3 className="font-bold">Password & security</h3><p className="mt-1 text-sm text-muted">Password management will be available when the profile API is connected.</p></div></div>
    {authenticated && <div className="mt-8 flex justify-end"><button onClick={() => void logout()} className="focus-ring flex items-center justify-center gap-2 rounded-lg bg-rose-600 px-5 py-3 text-sm font-bold text-white hover:bg-rose-700"><SignOut size={19} /> Log out</button></div>}
  </div></main>;
}
