"use client";

import React from "react";
import Link from "next/link";
import { Bell, SignIn, UserCircle } from "@phosphor-icons/react";
import { useApp } from "@/components/app-provider";

export function AccountActions() {
  const { authenticated } = useApp();

  if (!authenticated) {
    return (
      <Link href="/auth" className="focus-ring flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-bold text-white hover:bg-navy">
        <SignIn size={18} />
        Sign in
      </Link>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <button className="focus-ring grid size-10 place-items-center rounded-full text-muted hover:bg-canvas" aria-label="Notifications">
        <Bell size={21} />
      </button>
      <Link href="/profile" className="focus-ring grid size-10 place-items-center rounded-full text-muted hover:bg-canvas" aria-label="Profile">
        <UserCircle size={32} weight="fill" />
      </Link>
    </div>
  );
}
