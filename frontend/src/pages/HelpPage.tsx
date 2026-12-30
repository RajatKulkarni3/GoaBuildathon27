import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

import { fetchHelpline, fetchLessons } from "../api/client";
import { useAppState } from "../components/AppContext";
import { getMessages } from "../i18n";

const COMMON_SCAMS = [
  {
    title: "Wedding invitation (.apk)",
    example: "“Please come to our wedding, open this card to see the venue.”",
    why: "A real wedding invitation is a photo or PDF — never an Android app file.",
  },
  {
    title: "Electricity bill disconnection",
    example: "“Your power will be cut tonight at 9 PM. Update bill using this app.”",
    why: "Utility companies never send app files over WhatsApp or SMS. Check your official bill app or website.",
  },
  {
    title: "Bank KYC expired",
    example: "“Dear customer, your account will be blocked. Install KYC_Update.apk.”",
    why: "Banks never ask you to install apps sent in chat links or share OTPs.",
  },
  {
    title: "Traffic e-challan / courier",
    example: "“Pending fine of Rs 1,000. Open challan.apk to view photo.”",
    why: "Check fines only on official government portals (such as parivahan.gov.in).",
  },
];

export function HelpPage() {
  const { locale } = useAppState();
  const t = getMessages(locale);
  const [country, setCountry] = useState("IN");
  const helplineQuery = useQuery({
    queryKey: ["helpline", country],
    queryFn: () => fetchHelpline(country),
  });
  const lessonsQuery = useQuery({
    queryKey: ["lessons"],
    queryFn: fetchLessons,
  });
  const location = useLocation();

  useEffect(() => {
    if (!location.hash || !lessonsQuery.data) return;
    const target = document.getElementById(location.hash.slice(1));
    if (target && typeof target.scrollIntoView === "function") {
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [location.hash, lessonsQuery.data]);

  const info = helplineQuery.data;

  return (
    <div className="flex flex-col gap-6">
      <h1 className="m-0 text-2xl font-bold">{t.help.title}</h1>

      {/* Emergency "I already installed it" checklist */}
      <section
        className="rounded-xl border-2 p-5 sm:p-6 flex flex-col gap-4"
        style={{
          backgroundColor: "var(--high-bg)",
          borderColor: "var(--high-border)",
          color: "var(--high-ink)",
        }}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="m-0 text-xl font-bold">{t.help.emergencyTitle}</h2>
          <label className="text-xs font-semibold flex items-center gap-2">
            {t.help.countryLabel}:
            <select
              value={country}
              onChange={(e) => setCountry(e.target.value)}
              className="min-h-[48px] rounded-lg border px-2 text-sm"
              style={{
                backgroundColor: "var(--bg-surface)",
                borderColor: "var(--border-strong)",
                color: "var(--ink-primary)",
              }}
            >
              <option value="IN">India</option>
              <option value="US">United States</option>
              <option value="GB">United Kingdom</option>
            </select>
          </label>
        </div>

        {info && (
          <>
            <ol className="m-0 pl-5 flex flex-col gap-2 text-base">
              {info.steps.map((step, i) => (
                <li key={i}>{step}</li>
              ))}
            </ol>

            <div
              className="rounded-lg border p-4 text-sm"
              style={{
                backgroundColor: "var(--bg-surface)",
                borderColor: "var(--border-default)",
                color: "var(--ink-primary)",
              }}
            >
              <p className="m-0 font-bold">{info.emergency_label}</p>
              <p className="m-0 mt-1">
                Report online:{" "}
                <a
                  href={info.portal_url}
                  target="_blank"
                  rel="noreferrer"
                  className="font-semibold underline"
                  style={{ color: "var(--accent-action)" }}
                >
                  {info.portal_label}
                </a>
              </p>
              <p className="m-0 mt-1 text-xs" style={{ color: "var(--ink-muted)" }}>
                {info.source_note}
              </p>
            </div>
          </>
        )}
      </section>

      {/* Common Scams */}
      <section className="flex flex-col gap-3">
        <h2 className="m-0 text-xl font-bold">{t.help.scamsTitle}</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {COMMON_SCAMS.map((scam) => (
            <article key={scam.title} className="card p-4 flex flex-col gap-1.5">
              <strong className="text-base">{scam.title}</strong>
              <p className="m-0 text-sm italic" style={{ color: "var(--ink-secondary)" }}>
                {scam.example}
              </p>
              <p className="m-0 text-sm">{scam.why}</p>
            </article>
          ))}
        </div>
      </section>

      {/* Short Lessons */}
      <section className="flex flex-col gap-3">
        <h2 className="m-0 text-xl font-bold">{t.help.lessonsTitle}</h2>
        <div className="flex flex-col gap-3">
          {(lessonsQuery.data ?? []).map((lesson) => (
            <article key={lesson.id} id={`lesson-${lesson.id}`} className="card p-4 scroll-mt-24">
              <h3 className="m-0 text-base font-semibold">{lesson.title}</h3>
              <p className="m-0 mt-1 text-sm" style={{ color: "var(--ink-secondary)" }}>
                {lesson.body}
              </p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
