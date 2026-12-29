import { Capacitor } from "@capacitor/core";

export interface PlatformAdapter {
  readonly name: "web" | "android";
  readonly isNative: boolean;
  getServerBaseUrl(): string;
  setServerBaseUrl(url: string): void;
  getAuthToken(): string | null;
  setAuthToken(token: string | null): void;
  shareText(title: string, text: string): Promise<"shared" | "copied" | "failed">;
}

const SERVER_URL_KEY = "vigil_server_url";
const TOKEN_KEY = "vigil_wifi_token";
const DEFAULT_ANDROID_USB_URL = "http://127.0.0.1:8000";

function safeGet(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function safeSet(key: string, val: string | null): void {
  try {
    if (val === null) localStorage.removeItem(key);
    else localStorage.setItem(key, val);
  } catch {
    // ignore storage quota/privacy errors
  }
}

export function getPlatform(): PlatformAdapter {
  const isNative = Capacitor.isNativePlatform();
  return {
    name: isNative ? "android" : "web",
    isNative,
    getServerBaseUrl(): string {
      const saved = safeGet(SERVER_URL_KEY);
      if (saved && saved.trim()) return saved.trim().replace(/\/+$/, "");
      return isNative ? DEFAULT_ANDROID_USB_URL : "";
    },
    setServerBaseUrl(url: string): void {
      const cleaned = url.trim().replace(/\/+$/, "");
      safeSet(SERVER_URL_KEY, cleaned || null);
    },
    getAuthToken(): string | null {
      return safeGet(TOKEN_KEY);
    },
    setAuthToken(token: string | null): void {
      safeSet(TOKEN_KEY, token && token.trim() ? token.trim() : null);
    },
    async shareText(title: string, text: string): Promise<"shared" | "copied" | "failed"> {
      if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
        try {
          await navigator.share({ title, text });
          return "shared";
        } catch {
          // user cancelled or unsupported — fall back to clipboard
        }
      }
      if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
        try {
          await navigator.clipboard.writeText(text);
          return "copied";
        } catch {
          return "failed";
        }
      }
      return "failed";
    },
  };
}
