"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { navigationItems } from "./navigation";

export function MobileNavigation() {
  const pathname = usePathname();

  return (
    <nav className="grid grid-cols-5 border-t border-line md:hidden" aria-label="Mobile navigation">
      {navigationItems.map(({ href, label, icon: Icon }) => {
        const selected = href === "/" ? pathname === "/" : pathname.startsWith(href.split("#")[0]);
        return (
          <Link
            key={href}
            href={href}
            className={`flex flex-col items-center gap-1 py-2 text-[11px] font-semibold ${selected ? "text-primary" : "text-muted"}`}
          >
            <Icon size={18} />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
