import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { fetchModelInfo } from "../api/client";
import { useAppState } from "../components/AppContext";
import { ChartCard } from "../components/ChartCard";
import { getMessages } from "../i18n";

const t = getMessages("en");

interface MetricsShape {
  model_version?: string;
  selected_model?: string;
  selected_threshold_val?: number;
  dataset?: {
    name?: string;
    warning?: string;
    rows_initial?: number;
    conflicting_label_rows_removed?: number;
    exact_duplicate_rows_removed?: number;
    rows_clean?: number;
    kept_features?: number;
    dropped_features?: number;
  };
  test_metrics?: {
    precision: number;
    recall: number;
    f1: number;
    pr_auc: number;
    false_positive_rate: number;
    confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
  };
  pr_curve?: { x: number; y: number }[];
  calibration_curve?: { predicted: number; observed: number }[];
  threshold_sweep?: { threshold: number; recall: number; false_positive_rate: number; precision: number }[];
  global_feature_importance?: { feature: string; importance: number }[];
  ablations?: Record<string, { feature_count: number; test_metrics: { f1: number; pr_auc: number; false_positive_rate: number } }>;
  evasion_stress_test?: { added_benign_features: number; original_mean_prob: number; perturbed_mean_prob: number; drop: number }[];
}

export function ModelPage() {
  const { expertMode } = useAppState();
  const [thrIdx, setThrIdx] = useState(3);
  const query = useQuery({
    queryKey: ["model-info"],
    queryFn: fetchModelInfo,
    enabled: expertMode,
  });

  if (!expertMode) {
    return (
      <div className="card p-6">
        <h1 className="m-0 text-xl font-bold">{t.model.title}</h1>
        <p className="m-0 mt-2 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {t.model.expertRequired}
        </p>
      </div>
    );
  }

  if (query.isPending) {
    return <div className="card p-6">Loading model evaluation...</div>;
  }

  const m = (query.data?.metrics ?? null) as MetricsShape | null;
  if (!query.data?.available || !m || !m.test_metrics) {
    return (
      <div className="card p-6">
        <h1 className="m-0 text-xl font-bold">{t.model.title}</h1>
        <p className="m-0 mt-2 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {query.data?.message || t.model.unavailable}
        </p>
      </div>
    );
  }

  const cm = m.test_metrics.confusion_matrix;
  const sweep = m.threshold_sweep ?? [];
  const currentSweep = sweep[Math.min(thrIdx, Math.max(sweep.length - 1, 0))];
  const pr = m.pr_curve ?? [];
  const cal = m.calibration_curve ?? [];
  const imp = (m.global_feature_importance ?? []).slice(0, 12);

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h1 className="m-0 text-2xl font-bold">{t.model.title}</h1>
        <p className="m-0 mt-1 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {m.model_version} · Selected: <strong>{m.selected_model}</strong> ·{" "}
          {m.dataset?.kept_features} mapped features ({m.dataset?.dropped_features} dropped).
        </p>
      </div>

      {/* Mandatory Drebin age warning */}
      <p
        className="m-0 rounded-xl border p-4 text-sm font-medium"
        style={{
          backgroundColor: "var(--review-bg)",
          borderColor: "var(--review-border)",
          color: "var(--review-ink)",
        }}
      >
        {m.dataset?.warning}
      </p>

      {/* Summary KPIs */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-sm">
        {[
          ["Precision", m.test_metrics.precision.toFixed(3)],
          ["Recall", m.test_metrics.recall.toFixed(3)],
          ["F1 score", m.test_metrics.f1.toFixed(3)],
          ["PR-AUC", m.test_metrics.pr_auc.toFixed(3)],
          ["False alarms (FPR)", `${(m.test_metrics.false_positive_rate * 100).toFixed(2)}%`],
        ].map(([label, val]) => (
          <div key={label} className="card p-3">
            <span className="block text-xs" style={{ color: "var(--ink-muted)" }}>
              {label}
            </span>
            <strong className="text-lg font-mono-num">{val}</strong>
          </div>
        ))}
      </div>

      {/* Threshold slider */}
      {currentSweep && (
        <section className="card p-5 flex flex-col gap-2">
          <h2 className="m-0 text-lg font-semibold">How does the threshold trade caught apps vs. false alarms?</h2>
          <p className="m-0 text-sm" style={{ color: "var(--ink-secondary)" }}>
            Slide to inspect validation-set binary metrics across probability thresholds. Note: the selected offline threshold ({m.selected_threshold_val ?? 0.45}) evaluates this model only — it does <strong>not</strong> change the live weighted risk score (0.6×rules + 0.4×model×100; bands 35 and 70).
          </p>
          <input
            type="range"
            min={0}
            max={Math.max(sweep.length - 1, 0)}
            value={Math.min(thrIdx, Math.max(sweep.length - 1, 0))}
            onChange={(e) => setThrIdx(Number(e.target.value))}
            aria-label="Probability threshold slider"
            className="w-full"
          />
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-sm font-mono-num">
            <span>Threshold: <strong>{currentSweep.threshold}</strong></span>
            <span>Caught (Recall): <strong>{(currentSweep.recall * 100).toFixed(1)}%</strong></span>
            <span>False alarms (FPR): <strong>{(currentSweep.false_positive_rate * 100).toFixed(2)}%</strong></span>
            <span>Precision: <strong>{(currentSweep.precision * 100).toFixed(1)}%</strong></span>
          </div>
        </section>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <ChartCard
          title={`Confusion matrix on unseen test split (${(cm.tn + cm.fp + cm.fn + cm.tp).toLocaleString()} apps)`}
          takeaway={`Caught ${cm.tp} malware apps, missed ${cm.fn}, flagged ${cm.fp} benign apps.`}
          height={250}
          option={{
            tooltip: {},
            grid: { left: 60, right: 20, top: 20, bottom: 40, containLabel: true },
            xAxis: { type: "category", data: ["Predicted Benign", "Predicted Malware"] },
            yAxis: { type: "category", data: ["Actual Malware", "Actual Benign"] },
            visualMap: { min: 0, max: Math.max(cm.tn, cm.tp), show: false },
            series: [
              {
                type: "heatmap",
                label: { show: true, fontSize: 14 },
                data: [
                  [0, 1, cm.tn],
                  [1, 1, cm.fp],
                  [0, 0, cm.fn],
                  [1, 0, cm.tp],
                ],
              },
            ],
          }}
          tableHeaders={["Actual \\ Predicted", "Benign", "Malware"]}
          tableRows={[
            ["Benign", cm.tn, cm.fp],
            ["Malware", cm.fn, cm.tp],
          ]}
        />

        <ChartCard
          title="Precision-Recall curve on held-out test set"
          takeaway={`PR-AUC = ${m.test_metrics.pr_auc.toFixed(4)} across deduplicated Drebin-215 apps.`}
          height={250}
          option={{
            tooltip: { trigger: "axis" },
            xAxis: { type: "value", name: "Recall", max: 1 },
            yAxis: { type: "value", name: "Precision", min: 0, max: 1 },
            series: [{ type: "line", data: pr.map((p) => [p.x, p.y]), itemStyle: { color: "#175cd3" } }],
          }}
          tableHeaders={["Recall", "Precision"]}
          tableRows={pr.slice(0, 15).map((p) => [p.x, p.y])}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <ChartCard
          title="Are the predicted probabilities well calibrated?"
          takeaway="Closer to the diagonal means predicted percentages match actual observed rates."
          height={250}
          option={{
            tooltip: { trigger: "axis" },
            xAxis: { type: "value", name: "Predicted", max: 1 },
            yAxis: { type: "value", name: "Observed", max: 1 },
            series: [
              { name: "Calibrated", type: "line", data: cal.map((p) => [p.predicted, p.observed]), itemStyle: { color: "#175cd3" } },
              { name: "Ideal", type: "line", lineStyle: { type: "dashed", color: "#6e7b71" }, data: [[0, 0], [1, 1]], symbol: "none" },
            ],
          }}
          tableHeaders={["Predicted", "Observed"]}
          tableRows={cal.map((p) => [p.predicted, p.observed])}
        />

        <ChartCard
          title="Which features mattered most across the training set?"
          takeaway="Global importance from the trained model (Drebin-215, 2010–2012)."
          height={250}
          option={{
            tooltip: { trigger: "axis" },
            grid: { left: 12, right: 20, top: 12, bottom: 24, containLabel: true },
            xAxis: { type: "value" },
            yAxis: { type: "category", data: imp.map((x) => x.feature).reverse() },
            series: [{ type: "bar", data: imp.map((x) => x.importance).reverse(), itemStyle: { color: "#6b21a8" } }],
          }}
          tableHeaders={["Feature", "Importance"]}
          tableRows={imp.map((x) => [x.feature, x.importance])}
        />
      </div>

      {/* Evasion & Ablations tables */}
      <section className="card p-5 overflow-x-auto">
        <h2 className="m-0 text-lg font-semibold mb-2">Ablations & evasion stress test</h2>
        <p className="m-0 text-sm mb-3" style={{ color: "var(--ink-secondary)" }}>
          Before splitting, {m.dataset?.conflicting_label_rows_removed?.toLocaleString()} conflicting-label rows and{" "}
          {m.dataset?.exact_duplicate_rows_removed?.toLocaleString()} exact duplicates were removed from{" "}
          {m.dataset?.rows_initial?.toLocaleString()} rows.
        </p>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr style={{ backgroundColor: "var(--bg-subtle)" }}>
              <th className="border p-2 text-left" style={{ borderColor: "var(--border-default)" }}>Feature subset</th>
              <th className="border p-2 text-left" style={{ borderColor: "var(--border-default)" }}>Features</th>
              <th className="border p-2 text-left" style={{ borderColor: "var(--border-default)" }}>F1</th>
              <th className="border p-2 text-left" style={{ borderColor: "var(--border-default)" }}>PR-AUC</th>
              <th className="border p-2 text-left" style={{ borderColor: "var(--border-default)" }}>FPR</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(m.ablations ?? {}).map(([name, val]) => (
              <tr key={name}>
                <td className="border p-2" style={{ borderColor: "var(--border-default)" }}>{name}</td>
                <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{val.feature_count}</td>
                <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{val.test_metrics.f1}</td>
                <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{val.test_metrics.pr_auc}</td>
                <td className="border p-2 font-mono-num" style={{ borderColor: "var(--border-default)" }}>{val.test_metrics.false_positive_rate}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
