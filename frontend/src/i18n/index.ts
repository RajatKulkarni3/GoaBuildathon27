import { en } from "./en";
import { hi } from "./hi";
import { mr } from "./mr";

export type Locale = "en" | "hi" | "mr";

type Widen<T> = T extends string
  ? string
  : T extends object
    ? { [K in keyof T]: Widen<T[K]> }
    : T;

export type Messages = Widen<typeof en> & {
  needsReviewNote?: string;
  check: Widen<typeof en.check> & { splitNotSupported?: string };
  result: Widen<typeof en.result> & {
    officialReminder?: string;
    bands?: Record<string, string>;
    headlines?: Record<string, string>;
    summaries?: Record<string, string>;
  };
};

type PartialOverride = {
  needsReviewNote: string;
  appName: string;
  appSubtitle: string;
  nav: Partial<Widen<typeof en.nav>>;
  expertToggle: string;
  status: Partial<Widen<typeof en.status>>;
  check: Partial<Widen<typeof en.check>> & { splitNotSupported?: string };
  result: Partial<Widen<typeof en.result>> & {
    officialReminder?: string;
    bands?: Record<string, string>;
    headlines?: Record<string, string>;
    summaries?: Record<string, string>;
  };
  help: Partial<Widen<typeof en.help>>;
};

function merge(override: PartialOverride): Messages {
  return {
    ...en,
    needsReviewNote: override.needsReviewNote,
    appName: override.appName,
    appSubtitle: override.appSubtitle,
    nav: { ...en.nav, ...override.nav },
    expertToggle: override.expertToggle,
    status: { ...en.status, ...override.status },
    check: { ...en.check, ...override.check },
    result: { ...en.result, ...override.result },
    help: { ...en.help, ...override.help },
  };
}

export function getMessages(locale: Locale = "en"): Messages {
  if (locale === "hi") return merge(hi);
  if (locale === "mr") return merge(mr);
  return en as Messages;
}

export const LOCALE_OPTIONS: { code: Locale; label: string }[] = [
  { code: "en", label: "EN" },
  { code: "hi", label: "हिंदी" },
  { code: "mr", label: "मराठी" },
];
