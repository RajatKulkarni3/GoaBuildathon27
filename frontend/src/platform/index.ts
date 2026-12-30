import { Capacitor, registerPlugin, type PluginListenerHandle } from "@capacitor/core";

export interface PendingSharedApk {
  pending: boolean;
  filename?: string;
  sizeBytes?: number;
  mimeType?: string;
  error?: string;
}

export interface ShareToScanUploadResult {
  id: string;
  status: string;
  stage_label: string;
  error_message?: string | null;
}

interface ShareToScanNativePlugin {
  getPendingShare(): Promise<PendingSharedApk>;
  discardPendingShare(): Promise<{ discarded: boolean }>;
  uploadPendingShare(options: {
    serverUrl: string;
    authToken?: string;
    claimedType?: string;
    pastedMessage?: string;
  }): Promise<ShareToScanUploadResult>;
  addListener(
    eventName: "sharedApkReceived",
    listenerFunc: (data: PendingSharedApk) => void,
  ): Promise<PluginListenerHandle>;
}

const ShareToScan = registerPlugin<ShareToScanNativePlugin>("ShareToScan");

export interface PlatformAdapter {
  readonly name: "web" | "android";
  readonly isNative: boolean;
  getServerBaseUrl(): string;
  setServerBaseUrl(url: string): void;
  getAuthToken(): string | null;
  setAuthToken(token: string | null): void;
  getAuthTokenId(): string | null;
  setAuthTokenId(tokenId: string | null): void;
  getPendingShare(): Promise<PendingSharedApk>;
  discardPendingShare(): Promise<void>;
  uploadPendingShare(
    claimedType: string,
    pastedMessage?: string,
  ): Promise<ShareToScanUploadResult>;
  onSharedApkReceived(cb: (data: PendingSharedApk) => void): Promise<() => void>;
  shareText(title: string, text: string): Promise<"shared" | "copied" | "failed">;
}

const SERVER_URL_KEY = "vigil_server_url";
const TOKEN_KEY = "vigil_wifi_token";
const TOKEN_ID_KEY = "vigil_wifi_token_id";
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
    getAuthTokenId(): string | null {
      return safeGet(TOKEN_ID_KEY);
    },
    setAuthTokenId(tokenId: string | null): void {
      safeSet(TOKEN_ID_KEY, tokenId && tokenId.trim() ? tokenId.trim() : null);
    },
    async getPendingShare(): Promise<PendingSharedApk> {
      if (!isNative) return { pending: false };
      try {
        return await ShareToScan.getPendingShare();
      } catch {
        return { pending: false };
      }
    },
    async discardPendingShare(): Promise<void> {
      if (!isNative) return;
      try {
        await ShareToScan.discardPendingShare();
      } catch {
        // ignore if plugin unavailable
      }
    },
    async uploadPendingShare(
      claimedType: string,
      pastedMessage?: string,
    ): Promise<ShareToScanUploadResult> {
      const serverUrl = safeGet(SERVER_URL_KEY)?.trim().replace(/\/+$/, "") || DEFAULT_ANDROID_USB_URL;
      const authToken = safeGet(TOKEN_KEY) ?? undefined;
      return ShareToScan.uploadPendingShare({
        serverUrl,
        authToken,
        claimedType: claimedType || "not_sure",
        pastedMessage: pastedMessage?.trim() || undefined,
      });
    },
    async onSharedApkReceived(cb: (data: PendingSharedApk) => void): Promise<() => void> {
      if (!isNative) return () => {};
      try {
        const handle = await ShareToScan.addListener("sharedApkReceived", cb);
        return () => {
          void handle.remove();
        };
      } catch {
        return () => {};
      }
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
