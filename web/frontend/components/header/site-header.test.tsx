import React from "react";
import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { SiteHeader } from "./site-header";
import { AppProvider } from "@/components/app-provider";

vi.mock("next/navigation", () => ({
  usePathname: () => "/favorites",
}));

describe("SiteHeader", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it("renders one reusable navigation with the current route highlighted", () => {
    render(<AppProvider><SiteHeader /></AppProvider>);

    expect(screen.getByRole("link", { name: "MediTranslate" })).toHaveAttribute("href", "/");
    expect(screen.getAllByRole("link", { name: "Articles" })[0]).toHaveAttribute("href", "/articles");
    expect(screen.getAllByRole("link", { name: "Favorites" })[0]).toHaveClass("text-primary");
  });
});
