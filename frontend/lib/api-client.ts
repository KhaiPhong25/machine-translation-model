"use client";

/** Typed browser client for the endpoints published by the backend OpenAPI document. */

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1").replace(
  /\/$/,
  "",
);
const ACCESS_TOKEN_KEY = "meditranslate.access_token";
const REFRESH_TOKEN_KEY = "meditranslate.refresh_token";
export const SESSION_CHANGED_EVENT = "meditranslate:session-changed";

export type TokenPair = {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  expires_in: number;
};

export type User = {
  id: string;
  name: string;
  email: string;
  role: string;
  status: string;
  created_at: string;
};

export type Category = { id: string; name: string; slug: string };
export type Author = { id: string; display_name: string; orcid: string | null };

export type ArticleListItem = {
  id: string;
  title: string;
  abstract_en: string | null;
  category: Category | null;
  authors: Author[];
  source_name: string | null;
  source_url: string | null;
  publication_date: string | null;
  thumbnail_url: string | null;
  is_featured: boolean;
  is_open_access: boolean;
  is_favorite: boolean;
};

export type ArticleDetail = ArticleListItem & {
  external_source: string;
  external_id: string;
  pmid: string | null;
  pmcid: string | null;
  doi: string | null;
  content_en: string;
  content_structure: Array<Record<string, unknown>>;
  language: string;
  license: string | null;
  content_hash: string;
};

export type ArticleListResponse = {
  items: ArticleListItem[];
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
};

export type Translation = {
  id: string;
  article_id: string;
  article_title: string;
  original_text_en: string;
  translated_text_vi: string;
  model_id: string;
  chunks_translated: number;
  created_at: string;
};

export type TextTranslation = {
  original_text_en: string;
  translated_text_vi: string;
  model_id: string;
  chunks_translated: number;
};

export type TranslationHistoryItem = Pick<
  Translation,
  "id" | "article_id" | "article_title" | "translated_text_vi" | "model_id" | "created_at"
>;

export type TranslationHistoryResponse = {
  items: TranslationHistoryItem[];
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
};

export type ArticleSort = "newest" | "oldest" | "title_asc" | "title_desc" | "relevance";

export type ArticleListParams = {
  q?: string;
  category?: string;
  source?: string;
  featured?: boolean;
  published_from?: string;
  published_to?: string;
  sort?: ArticleSort;
  page?: number;
  page_size?: number;
};

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

let refreshPromise: Promise<TokenPair> | null = null;

function isBrowser(): boolean {
  return typeof window !== "undefined";
}

function getStorage(): Storage | null {
  if (!isBrowser()) return null;
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

function getStoredTokens(): TokenPair | null {
  const storage = getStorage();
  if (!storage) return null;
  const accessToken = storage.getItem(ACCESS_TOKEN_KEY);
  const refreshToken = storage.getItem(REFRESH_TOKEN_KEY);
  if (!accessToken || !refreshToken) return null;
  return { access_token: accessToken, refresh_token: refreshToken, token_type: "bearer", expires_in: 0 };
}

function saveTokens(tokens: TokenPair): void {
  const storage = getStorage();
  if (!storage) return;
  storage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
  storage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
  window.dispatchEvent(new Event(SESSION_CHANGED_EVENT));
}

export function clearTokens(): void {
  const storage = getStorage();
  storage?.removeItem(ACCESS_TOKEN_KEY);
  storage?.removeItem(REFRESH_TOKEN_KEY);
  if (isBrowser()) window.dispatchEvent(new Event(SESSION_CHANGED_EVENT));
}

export function hasSession(): boolean {
  return getStoredTokens() !== null;
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (response.ok) {
    if (response.status === 204) return undefined as T;
    return (await response.json()) as T;
  }
  const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
  throw new ApiError(payload?.detail ?? "The request could not be completed.", response.status);
}

async function refreshAccessToken(): Promise<TokenPair> {
  const tokens = getStoredTokens();
  if (!tokens) throw new ApiError("Authentication required", 401);
  if (!refreshPromise) {
    refreshPromise = fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: tokens.refresh_token }),
    })
      .then(parseResponse<TokenPair>)
      .then((nextTokens) => {
        saveTokens(nextTokens);
        return nextTokens;
      })
      .catch((error: unknown) => {
        clearTokens();
        throw error;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

async function request<T>(
  path: string,
  init: RequestInit = {},
  authenticated = false,
  retriedAfterRefresh = false,
): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (authenticated) {
    const tokens = getStoredTokens();
    if (!tokens) throw new ApiError("Authentication required", 401);
    headers.set("Authorization", `Bearer ${tokens.access_token}`);
  }
  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers });
  if (response.status === 401 && authenticated && !retriedAfterRefresh) {
    await refreshAccessToken();
    return request<T>(path, init, authenticated, true);
  }
  return parseResponse<T>(response);
}

async function requestFile(path: string, retriedAfterRefresh = false): Promise<Blob> {
  const tokens = getStoredTokens();
  if (!tokens) throw new ApiError("Authentication required", 401);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { Authorization: `Bearer ${tokens.access_token}` },
  });
  if (response.status === 401 && !retriedAfterRefresh) {
    await refreshAccessToken();
    return requestFile(path, true);
  }
  if (!response.ok) await parseResponse(response);
  return response.blob();
}

function queryString(params: ArticleListParams): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") search.set(key, String(value));
  }
  const encoded = search.toString();
  return encoded ? `?${encoded}` : "";
}

export const authApi = {
  async register(input: {
    name: string;
    email: string;
    password: string;
    password_confirmation: string;
  }): Promise<User> {
    return request<User>("/auth/register", { method: "POST", body: JSON.stringify(input) });
  },
  async login(email: string, password: string): Promise<TokenPair> {
    const tokens = await request<TokenPair>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    saveTokens(tokens);
    return tokens;
  },
  async logout(): Promise<void> {
    const tokens = getStoredTokens();
    if (!tokens) return;
    try {
      await request<void>("/auth/logout", {
        method: "POST",
        body: JSON.stringify({ refresh_token: tokens.refresh_token }),
      });
    } finally {
      clearTokens();
    }
  },
  refresh: refreshAccessToken,
};

export const articlesApi = {
  list(params: ArticleListParams = {}): Promise<ArticleListResponse> {
    return request<ArticleListResponse>(`/articles${queryString(params)}`, {}, hasSession());
  },
  get(articleId: string): Promise<ArticleDetail> {
    return request<ArticleDetail>(`/articles/${articleId}`, {}, hasSession());
  },
};

export const favoritesApi = {
  list(page = 1, pageSize = 20): Promise<ArticleListResponse> {
    return request<ArticleListResponse>(`/favorites?page=${page}&page_size=${pageSize}`, {}, true);
  },
  save(articleId: string): Promise<{ article_id: string; saved: boolean }> {
    return request(`/articles/${articleId}/save`, { method: "POST" }, true);
  },
  unsave(articleId: string): Promise<void> {
    return request<void>(`/articles/${articleId}/save`, { method: "DELETE" }, true);
  },
};

export const translationsApi = {
  translateText(text: string): Promise<TextTranslation> {
    return request<TextTranslation>(
      "/translations/translate",
      { method: "POST", body: JSON.stringify({ text }) },
      true,
    );
  },
  translate(articleId: string): Promise<Translation> {
    return request<Translation>(`/articles/${articleId}/translate`, { method: "POST" }, true);
  },
  get(translationId: string): Promise<Translation> {
    return request<Translation>(`/translations/${translationId}`, {}, true);
  },
  list(page = 1, pageSize = 20): Promise<TranslationHistoryResponse> {
    return request<TranslationHistoryResponse>(
      `/translations?page=${page}&page_size=${pageSize}`,
      {},
      true,
    );
  },
  exportPdf(translationId: string): Promise<Blob> {
    return requestFile(`/translations/${translationId}/export.pdf`);
  },
};
