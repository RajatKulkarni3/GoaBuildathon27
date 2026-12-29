import { useQuery } from "@tanstack/react-query";

import { fetchAnalytics } from "../api/client";
import { useAppState } from "../components/AppContext";
import { ChartCard } from "../components/ChartCard";
import { getMessages } from "../i18n";

const t = getMessages("en");

export function AnalyticsPage() {
  const { expertMode } = useAppState();
  const query = useQuery({
    queryKey: ["analytics"],
    queryFn: fetchAnalytics,
    enabled: expertMode,
  });

  if (!expertMode) {
    return (
      <div className="card p-6">
        <h1 className="m-0 text-xl font-bold">{t.analytics.title}</h1>
        <p className="m-0 mt-2 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {t.analytics.expertRequired}
        </p>
      </div>
    );
  }

  const data = query.data;
  if (!data || data.total_scans === 0) {
    return (
      <div className="card p-6">
        <h1 className="m-0 text-xl font-bold">{t.analytics.title}</h1>
        <p className="m-0 mt-2 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {t.analytics.empty}
        </p>
      </div>
    );
  }

  const bands = data.band_distribution ?? [];
  const overTime = data.scans_over_time ?? [];
  const topFindings = data.top_findings ?? [];
  const heat = data.permission_heatmap ?? [];
  const heatPerms = Array.from(new Set(heat.map((h) => h.permission)));
  const heatBands = ["High risk", "Needs review", "No major indicators found"];

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h1 className="m-0 text-2xl font-bold">{t.analytics.title}</h1>
        <p className="m-0 mt-1 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {data.total_scans} real completed scan(s). {data.note}
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <ChartCard
          title="How are checked apps distributed across risk bands?"
          takeaway={`Out of ${data.total_scans} real scans, ${bands.find((b) => b.label === "High risk")?.count ?? 0} landed in High risk.`}
          option={{
            tooltip: { trigger: "axis" },
            xAxis: { type: "category", data: bands.map((b) => b.label) },
            yAxis: { type: "value", minInterval: 1 },
            series: [
              {
                type: "bar",
                data: bands.map((b) => ({
                  value: b.count,
                  itemStyle: {
                    color:
                      b.label === "High risk"
                        ? "#b42318"
                        : b.label === "Needs review"
                          ? "#b54708"
                          : "#1d4ed8",
                  },
                })),
              },
            ],
          }}
          tableHeaders={["Band", "Count"]}
          tableRows={bands.map((b) => [b.label, b.count])}
        />

        <ChartCard
          title="How many apps were checked over time?"
          takeaway="Daily count of completed static scans stored locally on this computer."
          option={{
            tooltip: { trigger: "axis" },
            xAxis: { type: "category", data: overTime.map((p) => p.date) },
            yAxis: { type: "value", minInterval: 1 },
            series: [{ type: "line", data: overTime.map((p) => p.count), itemStyle: { color: "#175cd3" } }],
          }}
          tableHeaders={["Date", "Scans"]}
          tableRows={overTime.map((p) => [p.date, p.count])}
        />
      </div>

      {topFindings.length > 0 && (
        <ChartCard
          title="Which warning signs appeared most often?"
          takeaway="Excludes informational-only items like basic internet access."
          height={Math.max(240, topFindings.length * 32)}
          option={{
            tooltip: { trigger: "axis" },
            grid: { left: 16, right: 24, top: 12, bottom: 24, containLabel: true },
            xAxis: { type: "value", minInterval: 1 },
            yAxis: { type: "category", data: topFindings.map((f) => f.label).reverse() },
            series: [{ type: "bar", data: topFindings.map((f) => f.count).reverse(), itemStyle: { color: "#b42318" } }],
          }}
          tableHeaders={["Finding", "Occurrences"]}
          tableRows={topFindings.map((f) => [f.label, f.count])}
        />
      )}

      {heatPerms.length > 0 && (
        <ChartCard
          title="Which permissions appear in each risk band?"
          takeaway="Heatmap of the most frequent permissions observed across stored scans."
          height={Math.max(260, heatPerms.length * 28)}
          option={{
            tooltip: { position: "top" },
            grid: { left: 16, right: 24, top: 16, bottom: 48, containLabel: true },
            xAxis: { type: "category", data: heatBands },
            yAxis: { type: "category", data: heatPerms },
            visualMap: { min: 0, max: Math.max(...heat.map((h) => h.count), 1), show: false },
            series: [
              {
                type: "heatmap",
                label: { show: true },
                data: heat.map((h) => [heatBands.indexOf(h.band), heatPerms.indexOf(h.permission), h.count]),
              },
            ],
          }}
          tableHeaders={["Permission", "Band", "Count"]}
          tableRows={heat.map((h) => [h.permission, h.band, h.count])}
        />
      )}
    </div>
  );
}
