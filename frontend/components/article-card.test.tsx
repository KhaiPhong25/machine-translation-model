import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ArticleCard } from "./article-card";
import type { ArticleListItem } from "@/lib/api-client";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
vi.mock("./app-provider", () => ({
  useApp: () => ({ isFavorite: () => false, saveFavorite: vi.fn(), removeFavorite: vi.fn() }),
}));
vi.mock("@/lib/api-client", () => ({
  ApiError: class ApiError extends Error {},
  favoritesApi: { save: vi.fn(), unsave: vi.fn() },
}));

describe("ArticleCard", () => {
  it("links to the article detail page instead of starting translation", () => {
    render(<ArticleCard article={{
      id: "article-1", title: "Cardiac study", abstract_en: null, category: null, authors: [],
      source_name: null, source_url: null, publication_date: null, thumbnail_url: null,
      is_featured: false, is_open_access: true, is_favorite: false,
    } as ArticleListItem} />);

    expect(screen.getByRole("link", { name: "View details →" })).toHaveAttribute("href", "/articles/article-1");
  });
});
