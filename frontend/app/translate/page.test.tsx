import React from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import TranslatePage from "./page";
import { articlesApi, translationsApi } from "@/lib/api-client";

vi.mock("@/lib/api-client", () => ({
  ApiError: class ApiError extends Error { status = 500; },
  articlesApi: { get: vi.fn() },
  translationsApi: { exportPdf: vi.fn(), translate: vi.fn(), translateText: vi.fn() },
}));

const translateText = vi.mocked(translationsApi.translateText);
const translateArticle = vi.mocked(translationsApi.translate);
const getArticle = vi.mocked(articlesApi.get);
const exportPdf = vi.mocked(translationsApi.exportPdf);

describe("TranslatePage", () => {
  afterEach(() => cleanup());

  beforeEach(() => {
    window.history.replaceState({}, "", "/translate");
    translateText.mockReset();
    translateArticle.mockReset();
    getArticle.mockReset();
    exportPdf.mockReset();
    translateText.mockResolvedValue({
      original_text_en: "Medical source",
      translated_text_vi: "Nguồn y khoa",
      model_id: "model-id",
      chunks_translated: 1,
    });
  });

  it("restores PDF export after translating an unchanged article", async () => {
    window.history.replaceState({}, "", "/translate?article_id=article-1");
    getArticle.mockResolvedValue({ id: "article-1", title: "Medical article", content_en: "Article source" } as Awaited<ReturnType<typeof articlesApi.get>>);
    translateArticle.mockResolvedValue({
      id: "translation-1", article_id: "article-1", article_title: "Medical article",
      original_text_en: "Article source", translated_text_vi: "Bản dịch", model_id: "model-id",
      chunks_translated: 1, created_at: "2026-08-30T00:00:00Z",
    });
    exportPdf.mockResolvedValue(new Blob(["pdf"], { type: "application/pdf" }));
    const createObjectUrl = vi.fn(() => "blob:pdf");
    const revokeObjectUrl = vi.fn();
    Object.defineProperty(URL, "createObjectURL", { value: createObjectUrl, configurable: true });
    Object.defineProperty(URL, "revokeObjectURL", { value: revokeObjectUrl, configurable: true });
    const clickLink = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);

    render(<TranslatePage />);
    await screen.findByDisplayValue("Article source");
    fireEvent.click(screen.getByRole("button", { name: "Translate to Vietnamese" }));
    fireEvent.click(await screen.findByRole("button", { name: "Export PDF" }));

    await waitFor(() => expect(exportPdf).toHaveBeenCalledWith("translation-1"));
    expect(createObjectUrl).toHaveBeenCalled();
    expect(revokeObjectUrl).toHaveBeenCalledWith("blob:pdf");
    clickLink.mockRestore();
  });

  it("translates manually entered text in the shared workspace", async () => {
    render(<TranslatePage />);
    fireEvent.change(screen.getByLabelText("English source text"), { target: { value: "Medical source" } });
    fireEvent.click(screen.getByRole("button", { name: "Translate to Vietnamese" }));

    expect(await screen.findByText("Nguồn y khoa")).toBeInTheDocument();
    await waitFor(() => expect(translateText).toHaveBeenCalledWith("Medical source"));
  });
});
