"use client";

import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import { hasSession, SESSION_CHANGED_EVENT, type ArticleListItem } from "@/lib/api-client";

type AppState = {
  authenticated: boolean;
  favoriteArticles: ArticleListItem[];
  setFavoriteArticles: (articles: ArticleListItem[]) => void;
  isFavorite: (id: string) => boolean;
  saveFavorite: (article: ArticleListItem) => void;
  removeFavorite: (id: string) => void;
};

const AppContext = createContext<AppState | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [favoriteArticles, setFavoriteArticles] = useState<ArticleListItem[]>([]);
  const [authenticated, setAuthenticated] = useState(false);

  useEffect(() => {
    const syncSession = () => setAuthenticated(hasSession());
    syncSession();
    window.addEventListener(SESSION_CHANGED_EVENT, syncSession);
    return () => window.removeEventListener(SESSION_CHANGED_EVENT, syncSession);
  }, []);

  useEffect(() => {
    if (!authenticated) setFavoriteArticles([]);
  }, [authenticated]);

  const value = useMemo(() => ({
    authenticated,
    favoriteArticles,
    setFavoriteArticles,
    isFavorite: (id: string) => favoriteArticles.some((article) => article.id === id),
    saveFavorite: (article: ArticleListItem) => setFavoriteArticles((current) => current.some((item) => item.id === article.id) ? current : [...current, article]),
    removeFavorite: (id: string) => setFavoriteArticles((current) => current.filter((article) => article.id !== id)),
  }), [authenticated, favoriteArticles]);
  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const context = useContext(AppContext);
  if (!context) throw new Error("useApp must be used within AppProvider");
  return context;
}
