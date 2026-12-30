import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";

import { fetchHealth } from "../api/client";
import { getMessages, LOCALE_OPTIONS } from "../i18n";
import { getPlatform } from "../platform";
import { useAppState } from "./AppContext";
import { CheckCircleIcon, PlugOffIcon, ShieldIcon, SunMoonIcon } from "./Icons";

export function AppShell({ children }: { children: ReactNode }) {
  const platform = getPlatform();
  const { expertMode, setExpertMode, effectiveTheme, toggleTheme, locale, setLocale } = useAppState();
  const t = getMessages(locale);
  const serverUrl = platform.getServerBaseUrl() || "localhost";

  const healthQuery = useQuery({
    queryKey: ["health", serverUrl],
    queryFn: fetchHealth,
    retry: 1,
    refetchOnWindowFocus: false,
  });

  const primaryNav = [
    { to: "/", label: t.nav.check, end: true },
    { to: "/history", label: t.nav.history, end: false },
    { to: "/help", label: t.nav.help, end: false },
    { to: "/connect", label: t.nav.connect, end: false },
  ];
  const expertNav = expertMode
    ? [
        { to: "/analytics", label: t.nav.analytics, end: false },
        { to: "/model", label: t.nav.model, end: false },
      ]
    : [];
  const allNav = [...primaryNav, ...expertNav];

  return (
    <div
      className="min-h-screen flex flex-col"
      style={{
        paddingTop: "env(safe-area-inset-top)",
        paddingBottom: "calc(env(safe-area-inset-bottom) + 64px)",
      }}
    >
      <header
        className="border-b sticky top-0 z-20"
        style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-default)" }}
      >
        <div
          className={`mx-auto px-4 py-2 flex flex-wrap items-center justify-between gap-2 ${
            expertMode ? "max-w-6xl" : "max-w-3xl"
          }`}
        >
          <NavLink
            to="/"
            className="inline-flex items-center gap-2 no-underline min-h-[48px]"
            style={{ color: "var(--ink-primary)" }}
          >
            <span
              className="inline-flex items-center justify-center w-9 h-9 rounded-lg"
              style={{ backgroundColor: "var(--accent-action)", color: "var(--accent-on-action)" }}
            >
              <ShieldIcon className="w-5 h-5" />
            </span>
            <span className="leading-tight">
              <strong className="block text-base">{t.appName}</strong>
              <span className="block text-xs" style={{ color: "var(--ink-muted)" }}>
                {t.appSubtitle}
              </span>
            </span>
          </NavLink>

          <nav aria-label="Primary" className="hidden sm:flex items-center gap-1 flex-wrap">
            {allNav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className="inline-flex items-center justify-center min-h-[48px] px-3 rounded-lg text-sm font-semibold no-underline"
                style={({ isActive }) => ({
                  backgroundColor: isActive ? "var(--accent-action)" : "transparent",
                  color: isActive ? "var(--accent-on-action)" : "var(--ink-primary)",
                })}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2 flex-wrap">
            <div role="group" aria-label="Language" className="inline-flex rounded-lg border overflow-hidden" style={{ borderColor: "var(--border-default)" }}>
              {LOCALE_OPTIONS.map((opt) => (
                <button
                  key={opt.code}
                  type="button"
                  onClick={() => setLocale(opt.code)}
                  aria-pressed={locale === opt.code}
                  className="min-h-[48px] px-2.5 text-xs font-semibold border-0 cursor-pointer"
                  style={{
                    backgroundColor: locale === opt.code ? "var(--accent-action)" : "var(--bg-surface)",
                    color: locale === opt.code ? "var(--accent-on-action)" : "var(--ink-primary)",
                  }}
                >
                  {opt.label}
                </button>
              ))}
            </div>

            <label
              className="inline-flex items-center gap-2 min-h-[48px] px-3 rounded-lg border text-sm font-semibold cursor-pointer select-none"
              style={{
                backgroundColor: expertMode ? "var(--bg-subtle)" : "var(--bg-surface)",
                borderColor: expertMode ? "var(--border-strong)" : "var(--border-default)",
                color: "var(--ink-primary)",
              }}
            >
              <input
                type="checkbox"
                checked={expertMode}
                onChange={(e) => setExpertMode(e.target.checked)}
                aria-label={t.expertToggle}
                className="w-4 h-4 accent-blue-700"
              />
              <span>{t.expertToggle}</span>
            </label>

            <button
              type="button"
              onClick={toggleTheme}
              aria-label={effectiveTheme === "dark" ? t.theme.light : t.theme.dark}
              title={effectiveTheme === "dark" ? t.theme.light : t.theme.dark}
              className="inline-flex items-center justify-center min-h-[48px] min-w-[48px] rounded-lg border cursor-pointer"
              style={{
                backgroundColor: "var(--bg-surface)",
                borderColor: "var(--border-default)",
                color: "var(--ink-primary)",
              }}
            >
              <SunMoonIcon dark={effectiveTheme === "dark"} />
            </button>
          </div>
        </div>
      </header>

      <main
        className={`flex-1 w-full mx-auto px-4 py-6 ${
          expertMode ? "max-w-6xl" : "max-w-3xl"
        }`}
      >
        {"needsReviewNote" in t && (
          <p className="m-0 mb-3 text-xs rounded-lg border px-3 py-2" style={{ backgroundColor: "var(--review-bg)", borderColor: "var(--review-border)", color: "var(--review-ink)" }}>
            {String(t.needsReviewNote)}
          </p>
        )}
        {/* Connection banner (compact when healthy, clear actionable card when offline) */}
        <section aria-live="polite" data-testid="health-status" className="mb-5">
          {healthQuery.isPending && (
            <p className="m-0 text-sm" style={{ color: "var(--ink-muted)" }}>
              {t.status.checking}
            </p>
          )}

          {healthQuery.isSuccess && (
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border font-semibold"
                style={{
                  backgroundColor: "var(--ok-bg)",
                  borderColor: "var(--ok-border)",
                  color: "var(--ok-ink)",
                }}
              >
                <CheckCircleIcon className="w-4 h-4" />
                {t.status.connected} ({healthQuery.data.service})
              </span>
              {healthQuery.data.wifi_mode && (
                <span
                  className="px-3 py-1.5 rounded-full border font-semibold"
                  style={{
                    backgroundColor: "var(--review-bg)",
                    borderColor: "var(--review-border)",
                    color: "var(--review-ink)",
                  }}
                >
                  {t.status.wifiBadge}
                </span>
              )}
            </div>
          )}

          {healthQuery.isError && (
            <div
              className="rounded-xl border p-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3"
              style={{
                backgroundColor: "var(--review-bg)",
                borderColor: "var(--review-border)",
                color: "var(--review-ink)",
              }}
            >
              <div className="flex items-start gap-2">
                <PlugOffIcon className="w-5 h-5 shrink-0 mt-0.5" />
                <div>
                  <p className="m-0 font-semibold text-sm">{t.status.disconnected}</p>
                  <p className="m-0 text-xs mt-0.5">
                    {t.status.serverLabel}: {serverUrl}. {platform.isNative ? t.status.usbHint : ""}
                  </p>
                </div>
              </div>
              <div className="flex gap-2 shrink-0">
                <button
                  type="button"
                  onClick={() => healthQuery.refetch()}
                  className="btn-secondary px-4 text-sm"
                >
                  {t.status.retry}
                </button>
              </div>
            </div>
          )}
        </section>

        {children}
      </main>

      {/* Mobile bottom navigation (>= 48dp touch targets) */}
      <nav
        aria-label="Mobile"
        className="sm:hidden fixed bottom-0 left-0 right-0 z-20 border-t flex items-center justify-around overflow-x-auto"
        style={{
          backgroundColor: "var(--bg-surface)",
          borderColor: "var(--border-default)",
          paddingBottom: "env(safe-area-inset-bottom)",
        }}
      >
        {allNav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className="flex-1 min-w-[60px] inline-flex items-center justify-center min-h-[56px] px-2 text-xs font-semibold no-underline whitespace-nowrap"
            style={({ isActive }) => ({
              color: isActive ? "var(--accent-action)" : "var(--ink-secondary)",
              borderTop: isActive ? "3px solid var(--accent-action)" : "3px solid transparent",
            })}
          >
            {item.label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
