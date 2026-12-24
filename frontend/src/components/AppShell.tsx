import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";

import { fetchHealth } from "../api/client";
import { getMessages } from "../i18n";
import { getPlatform } from "../platform";

const t = getMessages("en");

const navItems = [
  { to: "/", label: t.nav.check, end: true },
  { to: "/result", label: t.nav.result, end: false },
  { to: "/history", label: t.nav.history, end: false },
  { to: "/help", label: t.nav.help, end: false },
];

export function AppShell({ children }: { children: ReactNode }) {
  const platform = getPlatform();
  const serverUrl = platform.getServerBaseUrl() || "same-origin";

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
    retry: 1,
  });

  return (
    <div
      className="min-h-screen flex flex-col"
      style={{
        paddingTop: "env(safe-area-inset-top)",
        paddingBottom: "env(safe-area-inset-bottom)",
      }}
    >
      <header
        className="border-b"
        style={{ backgroundColor: "var(--bg-surface)", borderColor: "var(--border-default)" }}
      >
        <div className="max-w-3xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="font-bold text-lg">{t.appName}</span>
            <span
              className="text-xs px-2 py-0.5 rounded-full border"
              style={{
                backgroundColor: "var(--bg-subtle)",
                borderColor: "var(--border-default)",
                color: "var(--ink-secondary)",
              }}
            >
              {t.stageBadge}
            </span>
          </div>

          <nav aria-label="Primary" className="flex flex-wrap gap-1">
            {navItems.map((item) => (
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
        </div>
      </header>

      <main className="flex-1 max-w-3xl w-full mx-auto px-4 py-6">
        <section
          aria-live="polite"
          data-testid="health-status"
          className="mb-6 rounded-xl border p-4"
          style={{
            backgroundColor: healthQuery.isSuccess ? "var(--ok-bg)" : "var(--warn-bg)",
            borderColor: "var(--border-default)",
            color: healthQuery.isSuccess ? "var(--ok-ink)" : "var(--warn-ink)",
          }}
        >
          {healthQuery.isPending && <p className="m-0">{t.status.checking}</p>}

          {healthQuery.isSuccess && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="m-0 font-semibold">
                {t.status.connected}: {healthQuery.data.service} ({healthQuery.data.status})
              </p>
              <span className="text-sm">
                {t.status.stageLabel}: {healthQuery.data.stage} · {t.status.serverLabel}:{" "}
                {serverUrl} ({platform.name})
              </span>
            </div>
          )}

          {healthQuery.isError && (
            <div className="flex flex-col gap-2">
              <p className="m-0 font-semibold">{t.status.disconnected}</p>
              <p className="m-0 text-sm">
                {t.status.serverLabel}: {serverUrl}. {platform.isNative ? t.status.usbHint : ""}
              </p>
              <div>
                <button
                  type="button"
                  onClick={() => healthQuery.refetch()}
                  className="min-h-[48px] px-4 rounded-lg font-semibold border cursor-pointer"
                  style={{
                    backgroundColor: "var(--bg-surface)",
                    borderColor: "var(--border-default)",
                    color: "var(--ink-primary)",
                  }}
                >
                  {t.status.retry}
                </button>
              </div>
            </div>
          )}
        </section>

        {children}
      </main>
    </div>
  );
}
