"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bell, BookOpenText, Heart, House, List, UserCircle } from "@phosphor-icons/react";
import { useApp } from "./app-provider";

const links = [
  { href: "/", label: "Home", icon: House },
  { href: "/#articles", label: "Articles", icon: BookOpenText },
  { href: "/favorites", label: "Favorites", icon: Heart },
  { href: "/history", label: "History", icon: List }
];

export function SiteHeader({ action = false }: { action?: boolean }) {
  const pathname = usePathname();
  const { profileName } = useApp();
  return (
    <header className="sticky top-0 z-40 border-b border-line/80 bg-white/95 backdrop-blur">
      <div className="page-shell flex h-[72px] items-center justify-between gap-5">
        <Link href="/" className="focus-ring flex items-center gap-2 rounded-lg text-lg font-bold text-navy">
          <span className="grid size-9 place-items-center rounded-lg bg-primary text-white"><BookOpenText size={21} weight="fill" /></span>
          <span>MediTranslate</span>
        </Link>
        <nav className="hidden items-center gap-7 md:flex" aria-label="Primary navigation">
          {links.map(({ href, label }) => {
            const selected = href === "/" ? pathname === "/" : pathname.startsWith(href.split("#")[0]) && href !== "/#articles";
            return <Link key={href} href={href} className={`focus-ring rounded py-2 text-sm font-semibold transition ${selected ? "text-primary" : "text-muted hover:text-ink"}`}>{label}</Link>;
          })}
        </nav>
        <div className="flex items-center gap-2">
          {action && <Link href="/translate/progress" className="focus-ring hidden rounded-lg bg-primary px-4 py-2.5 text-sm font-bold text-white hover:bg-navy sm:block">New Translation</Link>}
          <button className="focus-ring grid size-10 place-items-center rounded-full text-muted hover:bg-canvas" aria-label="Notifications"><Bell size={21} /></button>
          <Link href="/profile" className="focus-ring flex items-center gap-2 rounded-full p-1 text-muted hover:bg-canvas" aria-label={`${profileName}'s profile`}><UserCircle size={32} weight="fill" /></Link>
        </div>
      </div>
      <nav className="grid grid-cols-4 border-t border-line md:hidden" aria-label="Mobile navigation">
        {links.map(({ href, label, icon: Icon }) => <Link key={href} href={href} className="flex flex-col items-center gap-1 py-2 text-[11px] font-semibold text-muted"><Icon size={18} />{label}</Link>)}
      </nav>
    </header>
  );
}
