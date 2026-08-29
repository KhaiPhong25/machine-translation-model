import React from "react";
import Link from "next/link";
import { BookOpenText } from "@phosphor-icons/react";

export function Brand() {
  return (
    <Link href="/" className="focus-ring flex items-center gap-2 rounded-lg text-lg font-bold text-navy">
      <span className="grid size-9 place-items-center rounded-lg bg-primary text-white">
        <BookOpenText size={21} weight="fill" />
      </span>
      <span>MediTranslate</span>
    </Link>
  );
}
