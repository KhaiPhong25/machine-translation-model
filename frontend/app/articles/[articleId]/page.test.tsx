import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ArticleDetailPage from "./page";
import { articlesApi } from "@/lib/api-client";

vi.mock("next/navigation", () => ({ useParams: () => ({ articleId: "article-1" }) }));
vi.mock("@/lib/api-client", () => ({
  ApiError: class ApiError extends Error {},
  articlesApi: { get: vi.fn() },
}));

const getArticle = vi.mocked(articlesApi.get);

describe("ArticleDetailPage", () => {
  beforeEach(() => {
    getArticle.mockReset();
    getArticle.mockResolvedValue({
      id: "article-1",
      title: "Cardiac study",
      abstract_en: "A concise summary.",
      category: { id: "category-1", name: "Cardiology", slug: "cardiology" },
      authors: [{ id: "author-1", display_name: "Dr. Nguyen", orcid: null }],
      source_name: "Open Access Journal",
      source_url: "https://example.com/article-1",
      publication_date: "2026-08-23",
      thumbnail_url: null,
      is_featured: false,
      is_open_access: true,
      is_favorite: false,
      external_source: "Europe PMC",
      external_id: "PMC1",
      pmid: null,
      pmcid: "PMC1",
      doi: "10.1000/example",
      content_en: "The complete article content.",
      content_structure: [],
      language: "en",
      license: "CC BY",
      content_hash: "hash",
    });
  });

  it("loads and displays the full article with a translation action", async () => {
    render(<ArticleDetailPage />);

    expect(await screen.findByRole("heading", { name: "Cardiac study" })).toBeInTheDocument();
    expect(screen.getByText("The complete article content.")).toBeInTheDocument();
    expect(getArticle).toHaveBeenCalledWith("article-1");
    await waitFor(() => expect(screen.getByRole("link", { name: "Translate article" })).toHaveAttribute("href", "/translate/progress?article_id=article-1"));
  });
});
