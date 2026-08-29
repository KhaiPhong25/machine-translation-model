import { afterEach, describe, expect, it, vi } from "vitest";

import {
  articlesApi,
  authApi,
  clearTokens,
  favoritesApi,
  hasSession,
  SESSION_CHANGED_EVENT,
  translationsApi,
} from "./api-client";

describe("API client", () => {
  afterEach(() => {
    clearTokens();
    vi.unstubAllGlobals();
  });

  it("stores login tokens and sends them to protected Swagger endpoints", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        access_token: "access-one", refresh_token: "refresh-one", token_type: "bearer", expires_in: 900,
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ article_id: "article-1", saved: true }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    await authApi.login("user@example.com", "Strong#Pass1");
    await expect(favoritesApi.save("article-1")).resolves.toEqual({
      article_id: "article-1", saved: true,
    });

    expect(fetchMock.mock.calls[1][0]).toContain("/articles/article-1/save");
    expect(new Headers(fetchMock.mock.calls[1][1].headers).get("Authorization")).toBe("Bearer access-one");
  });

  it("sends the active session to article requests so favorite markers are returned", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        access_token: "access-one", refresh_token: "refresh-one", token_type: "bearer", expires_in: 900,
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        items: [], page: 1, page_size: 12, total_items: 0, total_pages: 0,
      }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    await authApi.login("user@example.com", "Strong#Pass1");
    await articlesApi.list({ page: 1, page_size: 12 });

    expect(fetchMock.mock.calls[1][0]).toContain("/articles?page=1&page_size=12");
    expect(new Headers(fetchMock.mock.calls[1][1].headers).get("Authorization")).toBe("Bearer access-one");
  });

  it("rotates tokens and retries one protected request after an expired access token", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        access_token: "expired-access", refresh_token: "refresh-one", token_type: "bearer", expires_in: 900,
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "Invalid access token" }), { status: 401 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        access_token: "fresh-access", refresh_token: "fresh-refresh", token_type: "bearer", expires_in: 900,
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ article_id: "article-1", saved: true }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    await authApi.login("user@example.com", "Strong#Pass1");
    await favoritesApi.save("article-1");

    expect(fetchMock.mock.calls[2][0]).toContain("/auth/refresh");
    expect(new Headers(fetchMock.mock.calls[3][1].headers).get("Authorization")).toBe("Bearer fresh-access");
  });

  it("translates an article and downloads its owner-scoped PDF", async () => {
    const translation = {
      id: "translation-1", article_id: "article-1", article_title: "Source", original_text_en: "English",
      translated_text_vi: "Tiếng Việt", model_id: "model", chunks_translated: 1, created_at: "2026-08-24T00:00:00Z",
    };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        access_token: "access-one", refresh_token: "refresh-one", token_type: "bearer", expires_in: 900,
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(translation), { status: 200 }))
      .mockResolvedValueOnce(new Response("%PDF-1.7", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    await authApi.login("user@example.com", "Strong#Pass1");
    await expect(translationsApi.translate("article-1")).resolves.toEqual(translation);
    await expect(translationsApi.exportPdf("translation-1")).resolves.toBeInstanceOf(Blob);

    expect(fetchMock.mock.calls[1][0]).toContain("/articles/article-1/translate");
    expect(fetchMock.mock.calls[2][0]).toContain("/translations/translation-1/export.pdf");
    expect(new Headers(fetchMock.mock.calls[2][1].headers).get("Authorization")).toBe("Bearer access-one");
  });

  it("sends free-form text to the authenticated translation endpoint", async () => {
    const translated = { original_text_en: "English", translated_text_vi: "Tiếng Việt", model_id: "model", chunks_translated: 1 };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        access_token: "access-one", refresh_token: "refresh-one", token_type: "bearer", expires_in: 900,
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(translated), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    await authApi.login("user@example.com", "Strong#Pass1");
    await expect(translationsApi.translateText("English")).resolves.toEqual(translated);

    expect(fetchMock.mock.calls[1][0]).toContain("/translations/translate");
    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({ text: "English" });
    expect(new Headers(fetchMock.mock.calls[1][1].headers).get("Authorization")).toBe("Bearer access-one");
  });

  it("loads translation history with the active user session", async () => {
    const history = { items: [], page: 1, page_size: 20, total_items: 0, total_pages: 0 };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        access_token: "access-one", refresh_token: "refresh-one", token_type: "bearer", expires_in: 900,
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(history), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    await authApi.login("user@example.com", "Strong#Pass1");
    await expect(translationsApi.list()).resolves.toEqual(history);

    expect(fetchMock.mock.calls[1][0]).toContain("/translations?page=1&page_size=20");
    expect(new Headers(fetchMock.mock.calls[1][1].headers).get("Authorization")).toBe("Bearer access-one");
  });

  it("clears tokens and notifies the application when logging out", async () => {
    const onSessionChanged = vi.fn();
    window.addEventListener(SESSION_CHANGED_EVENT, onSessionChanged);
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        access_token: "access-one", refresh_token: "refresh-one", token_type: "bearer", expires_in: 900,
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);

    await authApi.login("user@example.com", "Strong#Pass1");
    await authApi.logout();

    expect(fetchMock.mock.calls[1][0]).toContain("/auth/logout");
    expect(hasSession()).toBe(false);
    expect(onSessionChanged).toHaveBeenCalledTimes(2);
    window.removeEventListener(SESSION_CHANGED_EVENT, onSessionChanged);
  });
});
