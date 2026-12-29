export type ThemeMode = "system" | "light" | "dark";

const THEME_KEY = "vigil_theme_mode";

export function getSavedTheme(): ThemeMode {
  try {
    const val = localStorage.getItem(THEME_KEY);
    if (val === "light" || val === "dark" || val === "system") return val;
  } catch {
    // ignore storage errors
  }
  return "system";
}

export function applyTheme(mode: ThemeMode): "light" | "dark" {
  try {
    localStorage.setItem(THEME_KEY, mode);
  } catch {
    // ignore
  }
  const root = document.documentElement;
  if (mode === "system") {
    root.removeAttribute("data-theme");
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  }
  root.setAttribute("data-theme", mode);
  return mode;
}

export function getEffectiveTheme(): "light" | "dark" {
  const attr = document.documentElement.getAttribute("data-theme");
  if (attr === "dark" || attr === "light") return attr;
  return typeof window !== "undefined" &&
    window.matchMedia &&
    window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}
