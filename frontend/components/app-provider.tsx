"use client";

import { createContext, useContext, useMemo, useState } from "react";

type AppState = {
  favorites: string[];
  toggleFavorite: (id: string) => void;
  profileName: string;
  setProfileName: (name: string) => void;
};

const AppContext = createContext<AppState | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [favorites, setFavorites] = useState(["targeted-oncology", "autoimmune-biomarkers", "novel-beta-blockers"]);
  const [profileName, setProfileName] = useState("Dr. Sarah Jenkins");
  const value = useMemo(() => ({
    favorites,
    toggleFavorite: (id: string) => setFavorites((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id]),
    profileName,
    setProfileName
  }), [favorites, profileName]);
  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const context = useContext(AppContext);
  if (!context) throw new Error("useApp must be used within AppProvider");
  return context;
}
