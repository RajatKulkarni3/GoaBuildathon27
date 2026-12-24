import { Capacitor } from "@capacitor/core";

export interface PlatformAdapter {
  readonly name: "web" | "android";
  readonly isNative: boolean;
  getServerBaseUrl(): string;
}

const DEFAULT_ANDROID_USB_URL = "http://127.0.0.1:8000";

/**
 * Platform adapter isolating web vs. Capacitor Android differences.
 * Stage B will add file picking, share-to-scan, and report export here.
 */
export function getPlatform(): PlatformAdapter {
  const isNative = Capacitor.isNativePlatform();
  return {
    name: isNative ? "android" : "web",
    isNative,
    getServerBaseUrl(): string {
      if (isNative) {
        return DEFAULT_ANDROID_USB_URL;
      }
      return "";
    },
  };
}
