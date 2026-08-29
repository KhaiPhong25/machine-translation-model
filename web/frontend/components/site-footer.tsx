import Link from "next/link";
import { BookOpenText } from "@phosphor-icons/react/dist/ssr";

export function SiteFooter() {
  return (
    <footer className="mt-20 border-t border-line bg-white">
      <div className="page-shell flex flex-col items-center justify-between gap-5 py-8 text-sm text-muted md:flex-row">
        <div className="flex items-center gap-2 font-bold text-navy"><BookOpenText size={22} weight="fill" /> MediTranslate</div>
        <p>© 2026 MediTranslate AI. Medical translations require professional review.</p>
        <div className="flex gap-5"><Link href="#">Privacy</Link><Link href="#">Terms</Link><Link href="#">Support</Link></div>
      </div>
    </footer>
  );
}
