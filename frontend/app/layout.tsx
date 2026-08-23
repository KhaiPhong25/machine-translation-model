import type { Metadata } from "next";
import "./globals.css";
import { AppProvider } from "@/components/app-provider";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/header";

export const metadata: Metadata = {
  title: "MediTranslate",
  description: "English–Vietnamese medical research translation",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <AppProvider>
          <SiteHeader />
          {children}
          <SiteFooter />
        </AppProvider>
      </body>
    </html>
  );
}
