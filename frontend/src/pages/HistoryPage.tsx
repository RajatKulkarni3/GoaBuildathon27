import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";

import { deleteScan, fetchScanDetail, fetchScans } from "../api/client";
import { useAppState } from "../components/AppContext";
import { BandIcon, getBandStyle } from "../components/Icons";
import { getMessages } from "../i18n";

const t = getMessages("en");

export function HistoryPage() {
  const { expertMode } = useAppState();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [bandFilter, setBandFilter] = useState("");
  const [selected, setSelected] = useState<string[]>([]);

  const scansQuery = useQuery({
    queryKey: ["scans", search, bandFilter],
    queryFn: () => fetchScans(expertMode ? search : undefined, expertMode ? bandFilter : undefined),
  });

  const cmpA = useQuery({
    queryKey: ["scan", selected[0]],
    queryFn: () => fetchScanDetail(selected[0]),
    enabled: expertMode && selected.length === 2,
  });
  const cmpB = useQuery({
    queryKey: ["scan", selected[1]],
    queryFn: () => fetchScanDetail(selected[1]),
    enabled: expertMode && selected.length === 2,
  });

  function toggleSelect(id: string): void {
    setSelected((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  }

  async function onDelete(id: string): Promise<void> {
    await deleteScan(id);
    setSelected((prev) => prev.filter((x) => x !== id));
    await qc.invalidateQueries({ queryKey: ["scans"] });
  }

  const items = scansQuery.data?.items ?? [];

  return (
    <div className="flex flex-col gap-5">
      <h1 className="m-0 text-2xl font-bold">{t.history.title}</h1>

      {expertMode && (
        <div className="card p-4 flex flex-wrap gap-3 items-center">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t.history.searchPlaceholder}
            aria-label={t.history.searchPlaceholder}
            className="flex-1 min-w-[200px] min-h-[48px] rounded-lg border px-3 text-sm"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-strong)",
              color: "var(--ink-primary)",
            }}
          />
          <select
            value={bandFilter}
            onChange={(e) => setBandFilter(e.target.value)}
            aria-label="Filter by risk band"
            className="min-h-[48px] rounded-lg border px-3 text-sm"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-strong)",
              color: "var(--ink-primary)",
            }}
          >
            <option value="">{t.history.allBands}</option>
            <option value="High risk">High risk</option>
            <option value="Needs review">Needs review</option>
            <option value="No major indicators found">No major indicators found</option>
          </select>
          <span className="text-xs" style={{ color: "var(--ink-muted)" }}>
            {t.history.compareHint} ({selected.length}/2)
          </span>
        </div>
      )}

      {items.length === 0 ? (
        <div className="card p-8 text-center flex flex-col items-center gap-3">
          <h2 className="m-0 text-lg font-semibold">{t.history.emptyTitle}</h2>
          <p className="m-0 text-sm max-w-[50ch]" style={{ color: "var(--ink-secondary)" }}>
            {t.history.emptyBody}
          </p>
          <Link to="/" className="btn-primary px-6 inline-flex items-center no-underline">
            Check an app
          </Link>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {items.map((item) => {
            const band = item.band || "Needs review";
            const st = getBandStyle(band);
            return (
              <div key={item.id} className="card p-4 flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-start gap-3">
                  {expertMode && item.status === "done" && (
                    <input
                      type="checkbox"
                      checked={selected.includes(item.id)}
                      onChange={() => toggleSelect(item.id)}
                      aria-label={`Select ${item.filename} for comparison`}
                      className="w-5 h-5 mt-1"
                    />
                  )}
                  <div>
                    <Link
                      to={`/result/${item.id}`}
                      className="font-semibold no-underline hover:underline"
                      style={{ color: "var(--ink-primary)" }}
                    >
                      {item.filename}
                    </Link>
                    <p className="m-0 text-xs mt-0.5" style={{ color: "var(--ink-muted)" }}>
                      {new Date(item.created_at).toLocaleString()}
                      {item.package_name ? ` · ${item.package_name}` : ""}
                      {item.status !== "done" ? ` · Status: ${item.status}` : ""}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  {item.band && (
                    <span
                      className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full border text-xs font-semibold"
                      style={{ backgroundColor: st.bg, borderColor: st.border, color: st.ink }}
                    >
                      <BandIcon band={item.band} className="w-4 h-4" />
                      {item.band}
                      {expertMode && item.score !== null && item.score !== undefined
                        ? ` (${item.score})`
                        : ""}
                    </span>
                  )}
                  <Link to={`/result/${item.id}`} className="btn-secondary px-3 inline-flex items-center no-underline text-xs">
                    {t.history.open}
                  </Link>
                  <button
                    type="button"
                    onClick={() => void onDelete(item.id)}
                    className="btn-secondary px-3 text-xs"
                  >
                    {t.history.delete}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Side-by-side Expert Comparison */}
      {expertMode && selected.length === 2 && cmpA.data?.report && cmpB.data?.report && (
        <section className="card p-5">
          <h2 className="m-0 text-lg font-semibold mb-3">Side-by-side comparison</h2>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr style={{ backgroundColor: "var(--bg-subtle)" }}>
                  <th className="border p-2 text-left" style={{ borderColor: "var(--border-default)" }}>Metric</th>
                  <th className="border p-2 text-left" style={{ borderColor: "var(--border-default)" }}>{cmpA.data.report.filename}</th>
                  <th className="border p-2 text-left" style={{ borderColor: "var(--border-default)" }}>{cmpB.data.report.filename}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="border p-2 font-semibold" style={{ borderColor: "var(--border-default)" }}>Verdict</td>
                  <td className="border p-2" style={{ borderColor: "var(--border-default)" }}>{cmpA.data.report.score.band}</td>
                  <td className="border p-2" style={{ borderColor: "var(--border-default)" }}>{cmpB.data.report.score.band}</td>
                </tr>
                <tr>
                  <td className="border p-2 font-semibold" style={{ borderColor: "var(--border-default)" }}>Score</td>
                  <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{cmpA.data.report.score.total_score}</td>
                  <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{cmpB.data.report.score.total_score}</td>
                </tr>
                <tr>
                  <td className="border p-2 font-semibold" style={{ borderColor: "var(--border-default)" }}>Findings count</td>
                  <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{cmpA.data.report.findings?.length ?? 0}</td>
                  <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{cmpB.data.report.findings?.length ?? 0}</td>
                </tr>
                <tr>
                  <td className="border p-2 font-semibold" style={{ borderColor: "var(--border-default)" }}>Permissions count</td>
                  <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{cmpA.data.report.permissions?.length ?? 0}</td>
                  <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{cmpB.data.report.permissions?.length ?? 0}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
