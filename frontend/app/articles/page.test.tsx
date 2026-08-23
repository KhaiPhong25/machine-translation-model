import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ArticlesPage from "./page";
import { articlesApi } from "@/lib/api-client";

vi.mock("@/components/article-card", () => ({
  ArticleCard: ({ article }: { article: { title: string } }) => <article>{article.title}</article>,
}));

vi.mock("@/lib/api-client", () => ({
  ApiError: class ApiError extends Error {},
  articlesApi: { list: vi.fn() },
}));

const listArticles = vi.mocked(articlesApi.list);

describe("ArticlesPage", () => {
  beforeEach(() => {
    listArticles.mockReset();
    listArticles.mockResolvedValue({
      items: [{ id: "article-1", title: "Cardiac study" }],
      page: 1,
      page_size: 12,
      total_items: 1,
      total_pages: 1,
    } as Awaited<ReturnType<typeof articlesApi.list>>);
  });

  it("loads API articles and submits the search query", async () => {
    render(<ArticlesPage />);

    expect(await screen.findByText("Cardiac study")).toBeInTheDocument();
    expect(listArticles).toHaveBeenLastCalledWith({ page: 1, page_size: 12, q: undefined, sort: "newest" });

    fireEvent.change(screen.getByLabelText("Search articles"), { target: { value: "cardiac" } });
    fireEvent.click(screen.getByRole("button", { name: "Search" }));

    await waitFor(() => {
      expect(listArticles).toHaveBeenLastCalledWith({ page: 1, page_size: 12, q: "cardiac", sort: "newest" });
    });
  });
});
