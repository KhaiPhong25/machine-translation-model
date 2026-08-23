"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { navigationItems } from "./navigation";

export function DesktopNavigation() {
  const pathname = usePathname();

  return (
    <nav className="hidden items-center gap-7 md:flex" aria-label="Primary navigation">
      {navigationItems.map(({ href, label }) => {
        const selected = href === "/" ? pathname === "/" : pathname.startsWith(href.split("#")[0]);
        return (
          <Link
            key={href}
            href={href}
            className={`focus-ring rounded py-2 text-sm font-semibold transition ${selected ? "text-primary" : "text-muted hover:text-ink"}`}
          >
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
