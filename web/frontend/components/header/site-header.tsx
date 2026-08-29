"use client";

import React from "react";
import { AccountActions } from "./account-actions";
import { Brand } from "./brand";
import { DesktopNavigation } from "./desktop-navigation";
import { MobileNavigation } from "./mobile-navigation";

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-line/80 bg-white/95 backdrop-blur">
      <div className="page-shell flex h-[72px] items-center justify-between gap-5">
        <Brand />
        <DesktopNavigation />
        <AccountActions />
      </div>
      <MobileNavigation />
    </header>
  );
}
