import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

import { applyTheme, getEffectiveTheme, getSavedTheme, type ThemeMode } from "../theme";

interface AppState {
  expertMode: boolean;
  setExpertMode: (value: boolean) => void;
  themeMode: ThemeMode;
  effectiveTheme: "light" | "dark";
  toggleTheme: () => void;
}

const AppContext = createContext<AppState | null>(null);
const EXPERT_KEY = "vigil_expert_mode";

export function AppProvider({ children }: { children: ReactNode }) {
  const [expertMode, setExpertModeState] = useState<boolean>(() => {
    try {
      return localStorage.getItem(EXPERT_KEY) === "1";
    } catch {
      return false;
    }
  });
  const [themeMode, setThemeMode] = useState<ThemeMode>(() => getSavedTheme());
  const [effectiveTheme, setEffectiveTheme] = useState<"light" | "dark">(() =>
    getEffectiveTheme(),
  );

  useEffect(() => {
    setEffectiveTheme(applyTheme(themeMode));
  }, [themeMode]);

  const setExpertMode = (val: boolean) => {
    setExpertModeState(val);
    try {
      localStorage.setItem(EXPERT_KEY, val ? "1" : "0");
    } catch {
      // ignore
    }
  };

  const toggleTheme = () => {
    setThemeMode((prev) => {
      const current = prev === "system" ? getEffectiveTheme() : prev;
      return current === "dark" ? "light" : "dark";
    });
  };

  return (
    <AppContext.Provider
      value={{ expertMode, setExpertMode, themeMode, effectiveTheme, toggleTheme }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useAppState(): AppState {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useAppState must be used inside AppProvider");
  return ctx;
}
