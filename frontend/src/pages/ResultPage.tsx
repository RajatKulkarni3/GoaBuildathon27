import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { downloadExport, fetchScanDetail, type AnalysisReport } from "../api/client";
import { ChartCard } from "../components/ChartCard";
import { useAppState } from "../components/AppContext";
import { BandIcon, getBandStyle } from "../components/Icons";
import { Tooltip } from "../components/Tooltip";
import { shareOrDownloadWarningCard } from "../components/warningCard";
import { getMessages } from "../i18n";
import { getPlatform } from "../platform";

function ReportCharts({ report }: { report: AnalysisReport }) {
  const score = report.score;
  const contributions = report.model?.top_contributions ?? [];
  const permCmp = report.permission_comparison ?? [];
  const nodes = report.network_nodes ?? [];
  const edges = report.network_edges ?? [];

  const ruleContrib = Number((score.rule_score * score.rule_weight).toFixed(1));
  const modelContrib =
    score.model_score_component !== null && score.model_score_component !== undefined
      ? Number((score.model_score_component * score.model_weight).toFixed(1))
      : 0;

  return (
    <div className="flex flex-col gap-4">
      <ChartCard
        title="How did rules and the model combine into the final score?"
        takeaway={`Total ${score.total_score}/100: rules contributed ${ruleContrib} pts and the ML model contributed ${modelContrib} pts.`}
        height={220}
        option={{
          tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
          grid: { left: 16, right: 24, top: 20, bottom: 28, containLabel: true },
          xAxis: { type: "value", max: 100 },
          yAxis: { type: "category", data: ["Score breakdown"] },
          series: [
            { name: "Rule points", type: "bar", stack: "total", data: [ruleContrib], itemStyle: { color: "#b42318" } },
            { name: "Model points", type: "bar", stack: "total", data: [modelContrib], itemStyle: { color: "#175cd3" } },
            { name: "Claim bonus", type: "bar", stack: "total", data: [score.claim_bonus], itemStyle: { color: "#b54708" } },
          ],
        }}
        tableHeaders={["Component", "Weight", "Raw value", "Contribution"]}
        tableRows={[
          ["Rules", score.rule_weight, score.rule_score, ruleContrib],
          ["ML model", score.model_weight, score.model_score_component ?? "n/a", modelContrib],
          ["Claim mismatch bonus", "—", score.claim_bonus, score.claim_bonus],
          ["Final score", "—", "—", score.total_score],
        ]}
      />

      {contributions.length > 0 && (
        <ChartCard
          title="Which app signals pushed the model's estimate up or down? (Approximate — surrogate model)"
          takeaway="Approximate influence from a Logistic Regression surrogate model (not exact SHAP values of the selected gradient-boosting model). Positive bars raised the estimate; this is not proof of malicious behaviour."
          height={Math.max(240, contributions.length * 34)}
          option={{
            tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
            grid: { left: 12, right: 24, top: 16, bottom: 28, containLabel: true },
            xAxis: { type: "value" },
            yAxis: { type: "category", data: contributions.map((c) => c.label).reverse() },
            series: [
              {
                name: "Influence",
                type: "bar",
                data: contributions
                  .map((c) => ({
                    value: c.contribution,
                    itemStyle: { color: c.contribution >= 0 ? "#b42318" : "#175cd3" },
                  }))
                  .reverse(),
              },
            ],
          }}
          tableHeaders={["Feature", "Label", "Direction", "Influence"]}
          tableRows={contributions.map((c) => [c.feature, c.label, c.direction, c.contribution])}
        />
      )}

      {permCmp.length > 0 && (
        <ChartCard
          title="How common are this app's permissions in benign vs. malware apps?"
          takeaway="Compares each permission requested here against Drebin-215 dataset rates (2010–2012)."
          height={Math.max(260, permCmp.length * 38)}
          option={{
            tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
            legend: { top: 0 },
            grid: { left: 12, right: 20, top: 32, bottom: 24, containLabel: true },
            xAxis: { type: "value", max: 100, axisLabel: { formatter: "{value}%" } },
            yAxis: { type: "category", data: permCmp.map((p) => p.short_name) },
            series: [
              {
                name: "Benign rate (%)",
                type: "bar",
                data: permCmp.map((p) => Number(((p.benign_rate ?? 0) * 100).toFixed(1))),
                itemStyle: { color: "#175cd3" },
              },
              {
                name: "Malware rate (%)",
                type: "bar",
                data: permCmp.map((p) => Number(((p.malware_rate ?? 0) * 100).toFixed(1))),
                itemStyle: { color: "#b42318" },
              },
            ],
          }}
          tableHeaders={["Permission", "Benign rate", "Malware rate"]}
          tableRows={permCmp.map((p) => [
            p.short_name,
            `${((p.benign_rate ?? 0) * 100).toFixed(1)}%`,
            `${((p.malware_rate ?? 0) * 100).toFixed(1)}%`,
          ])}
        />
      )}

      {nodes.length > 1 && (
        <ChartCard
          title="What permissions, APIs, and domains link to this app?"
          takeaway="Shows direct static references extracted from the package (never contacted during checking)."
          height={320}
          option={{
            tooltip: {},
            series: [
              {
                type: "graph",
                layout: "force",
                roam: true,
                label: { show: true, position: "right", fontSize: 11 },
                force: { repulsion: 220, edgeLength: 75 },
                data: nodes.map((n) => ({
                  id: n.id,
                  name: n.label,
                  symbolSize: n.group === "app" ? 32 : 16,
                  itemStyle: {
                    color:
                      n.group === "app"
                        ? "#16201b"
                        : n.group === "permission"
                          ? "#b42318"
                          : n.group === "api"
                            ? "#b54708"
                            : "#6b21a8",
                  },
                })),
                links: edges.map((e) => ({ source: e.source, target: e.target })),
              },
            ],
          }}
          tableHeaders={["Source", "Relation", "Target"]}
          tableRows={edges.map((e) => [e.source, e.label, e.target])}
        />
      )}
    </div>
  );
}

export function ResultPage() {
  const { id } = useParams<{ id: string }>();
  const { expertMode, locale } = useAppState();
  const t = getMessages(locale);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [shareNote, setShareNote] = useState<string | null>(null);

  const query = useQuery({
    queryKey: ["scan", id],
    queryFn: () => fetchScanDetail(id!),
    enabled: Boolean(id),
    refetchInterval: (q) => {
      const st = q.state.data?.status;
      return st && st !== "done" && st !== "failed" ? 800 : false;
    },
  });

  if (!id) {
    return (
      <div className="card p-6 text-center flex flex-col items-center gap-3">
        <h1 className="m-0 text-xl font-bold">{t.result.emptyTitle}</h1>
        <p className="m-0 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {t.result.emptyBody}
        </p>
        <Link to="/" className="btn-primary px-6 inline-flex items-center no-underline">
          {t.result.backToCheck}
        </Link>
      </div>
    );
  }

  if (query.isPending) {
    return (
      <div className="card p-6 text-center">
        <p className="m-0 font-semibold">Loading report...</p>
      </div>
    );
  }

  if (query.isError || !query.data) {
    return (
      <div className="card p-6 text-center flex flex-col items-center gap-3">
        <h1 className="m-0 text-xl font-bold">Could not load this report</h1>
        <p className="m-0 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {query.error instanceof Error ? query.error.message : "Report not found."}
        </p>
        <Link to="/" className="btn-primary px-6 inline-flex items-center no-underline">
          {t.result.backToCheck}
        </Link>
      </div>
    );
  }

  if (query.data.status !== "done" || !query.data.report) {
    return (
      <div className="card p-6 text-center flex flex-col items-center gap-3">
        <h1 className="m-0 text-xl font-bold">{query.data.stage_label}</h1>
        {query.data.error_message && (
          <p className="m-0 text-sm" style={{ color: "var(--high-ink)" }}>
            {query.data.error_message}
          </p>
        )}
        <Link to="/" className="btn-secondary px-6 inline-flex items-center no-underline">
          {t.result.backToCheck}
        </Link>
      </div>
    );
  }

  const report = query.data.report;
  const bandStyle = getBandStyle(report.score.band);
  const showDetails = expertMode || detailsOpen;
  const localizedBand =
    "bands" in t.result
      ? (t.result.bands as Record<string, string>)[report.score.band] ?? report.score.band
      : report.score.band;
  const localizedHeadline =
    "headlines" in t.result
      ? (t.result.headlines as Record<string, string>)[report.score.band] ?? report.explanation.headline
      : report.explanation.headline;
  const localizedSummary =
    "summaries" in t.result
      ? (t.result.summaries as Record<string, string>)[report.score.band] ?? report.explanation.summary
      : report.explanation.summary;
  const localizedReminder =
    "officialReminder" in t.result
      ? String(t.result.officialReminder)
      : report.explanation.official_store_reminder;

  async function onShare(): Promise<void> {
    if (report.score.band === "No major indicators found") {
      const textRes = await getPlatform().shareText(
        `Vigil check: ${report.filename}`,
        report.explanation.share_summary,
      );
      if (textRes === "copied") setShareNote(t.result.copiedShare);
      else if (textRes === "failed") setShareNote("Could not share automatically. Use Print / Save HTML below.");
      return;
    }
    const res = await shareOrDownloadWarningCard(
      {
        band: report.score.band,
        headline: localizedHeadline,
        reasons: (report.explanation.top_reasons ?? []).slice(0, 3),
        nextStep: (report.explanation.next_steps ?? [])[0] ?? "Do not install apps sent in messages.",
        reminder: localizedReminder,
        helplineText: "India Cyber Crime Helpline: 1930  •  cybercrime.gov.in",
        locale,
        isSample: report.is_sample,
      },
      report.explanation.share_summary,
    );
    if (res === "shared_image") setShareNote("Warning card image shared.");
    else if (res === "downloaded_image") setShareNote("Warning card PNG saved — attach it in WhatsApp or SMS.");
    else if (res === "copied_text") setShareNote(t.result.copiedShare);
    else {
      const textRes = await getPlatform().shareText(
        `Vigil check: ${report.filename}`,
        report.explanation.share_summary,
      );
      if (textRes === "copied") setShareNote(t.result.copiedShare);
      else setShareNote("Could not share automatically. Use Print / Save HTML below.");
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link to="/" className="btn-secondary px-4 inline-flex items-center no-underline text-sm">
          ← {t.result.backToCheck}
        </Link>
        {report.is_sample && (
          <span
            className="px-3 py-1 rounded-full border text-xs font-semibold"
            style={{
              backgroundColor: "var(--sample-bg)",
              borderColor: "var(--sample-border)",
              color: "var(--sample-ink)",
            }}
          >
            {t.result.sampleNotice}
          </span>
        )}
      </div>

      {/* Verdict Hero — understand what to do in under 10 seconds */}
      <section
        data-testid="verdict-card"
        className="rounded-xl border-2 p-5 sm:p-6 flex flex-col gap-2"
        style={{
          backgroundColor: bandStyle.bg,
          borderColor: bandStyle.border,
          color: bandStyle.ink,
        }}
      >
        <div className="flex items-center gap-2 font-bold text-sm uppercase tracking-wide">
          <BandIcon band={report.score.band} className="w-7 h-7 shrink-0" />
          <span>{localizedBand}</span>
        </div>
        <h1 className="m-0 text-2xl sm:text-3xl font-bold leading-tight">
          {localizedHeadline}
        </h1>
        <p className="m-0 text-base">{localizedSummary}</p>
        <p className="m-0 mt-1 text-xs opacity-90">
          File: {report.filename} · Checked: {new Date(report.created_at).toLocaleString()}
        </p>
      </section>

      {/* Guard notices (incomplete parse / hidden code / novelty) */}
      {report.score.incomplete_parse_guard && (
        <p className="m-0 rounded-lg border p-3 text-sm" style={{ backgroundColor: "var(--review-bg)", borderColor: "var(--review-border)", color: "var(--review-ink)" }}>
          {t.result.incompleteWarning}
        </p>
      )}
      {report.score.hidden_code_guard && (
        <p className="m-0 rounded-lg border p-3 text-sm" style={{ backgroundColor: "var(--review-bg)", borderColor: "var(--review-border)", color: "var(--review-ink)" }}>
          {t.result.hiddenWarning}
        </p>
      )}

      {/* Up to 3 everyday reasons (technical rule names stay under Show details) */}
      <section className="card p-5">
        <h2 className="m-0 text-lg font-semibold mb-1">{t.result.reasonsHeading}</h2>
        <p className="m-0 text-xs mb-3" style={{ color: "var(--ink-muted)" }}>
          Plain-word summary — technical rule names are hidden under &ldquo;{t.result.showDetails}&rdquo;.
        </p>
        <ol className="m-0 pl-5 flex flex-col gap-2 text-base">
          {(report.explanation.top_reasons ?? []).slice(0, 3).map((reason, idx) => (
            <li key={idx}>{reason}</li>
          ))}
        </ol>
      </section>

      {/* Promise vs. Proof contradictions */}
      {(report.claim_check?.contradictions ?? []).length > 0 && (
        <section
          className="rounded-xl border p-5"
          style={{
            backgroundColor: "var(--review-bg)",
            borderColor: "var(--review-border)",
            color: "var(--review-ink)",
          }}
        >
          <h2 className="m-0 text-lg font-semibold mb-2">{t.result.contradictionsHeading}</h2>
          <ul className="m-0 pl-5 flex flex-col gap-1.5 text-sm">
            {(report.claim_check?.contradictions ?? []).map((c) => (
              <li key={c.finding_id}>{c.sentence}</li>
            ))}
          </ul>
          <p className="m-0 mt-2 text-xs">{report.claim_check?.proof_note}</p>
        </section>
      )}

      {/* Ordered Next Steps */}
      <section className="card p-5">
        <h2 className="m-0 text-lg font-semibold mb-3">{t.result.nextStepsHeading}</h2>
        <ul className="m-0 pl-5 flex flex-col gap-2 text-base">
          {(report.explanation.next_steps ?? []).map((step, idx) => (
            <li key={idx}>{step}</li>
          ))}
        </ul>

        <div className="flex flex-wrap gap-3 mt-5">
          <Link to="/help" className="btn-primary px-5 inline-flex items-center no-underline text-sm">
            {t.result.alreadyInstalled}
          </Link>
          <button type="button" onClick={() => void onShare()} className="btn-secondary px-5 text-sm">
            {t.result.shareTrusted}
          </button>
        </div>
        {shareNote && (
          <p className="m-0 mt-2 text-sm" style={{ color: "var(--ok-ink)" }}>
            {shareNote}
          </p>
        )}
      </section>

      {/* Official app store reminder (MANDATORY on every band including lowest) */}
      <p
        className="m-0 rounded-xl border p-4 text-sm font-medium"
        style={{
          backgroundColor: "var(--bg-subtle)",
          borderColor: "var(--border-default)",
          color: "var(--ink-primary)",
        }}
      >
        {localizedReminder}
      </p>

      {/* Show details toggle (Score, Evidence, Exports, Expert Charts) */}
      {!expertMode && (
        <button
          type="button"
          onClick={() => setDetailsOpen((p) => !p)}
          aria-expanded={showDetails}
          className="btn-secondary px-5 text-sm self-start"
        >
          {showDetails ? t.result.hideDetails : t.result.showDetails}
        </button>
      )}

      {showDetails && (
        <div className="flex flex-col gap-5">
          {/* Score & Exports */}
          <section className="card p-5 flex flex-col gap-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="m-0 text-lg font-semibold inline-flex items-center gap-1">
                  {t.result.scoreLabel}:{" "}
                  <span className="font-mono-num">{report.score.total_score} / 100</span>
                  <Tooltip
                    label="?"
                    content="Calculated deterministically from static rules (default 60%) and the trained ML model (default 40%). Any AI explainer can never change this number."
                  />
                </h2>
                <p className="m-0 text-xs" style={{ color: "var(--ink-muted)" }}>
                  {report.score.weights_note}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => {
                    void downloadExport(report.id, "json").catch((err) =>
                      setShareNote(err instanceof Error ? err.message : "Could not export JSON."),
                    );
                  }}
                  className="btn-secondary px-4 inline-flex items-center text-sm"
                >
                  {t.result.exportJson}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    void downloadExport(report.id, "html").catch((err) =>
                      setShareNote(err instanceof Error ? err.message : "Could not export HTML."),
                    );
                  }}
                  className="btn-secondary px-4 inline-flex items-center text-sm"
                >
                  {t.result.exportHtml}
                </button>
              </div>
            </div>

            {!report.model?.available && (
              <p className="m-0 rounded-lg border p-3 text-sm" style={{ backgroundColor: "var(--review-bg)", borderColor: "var(--review-border)", color: "var(--review-ink)" }}>
                <strong>Limited check: model not loaded.</strong> Deterministic static rules only were used. Run{" "}
                <code>uv run python ml/download.py &amp;&amp; uv run python ml/prepare.py &amp;&amp; uv run python ml/train.py</code>{" "}
                to enable the Drebin-215 model.
              </p>
            )}
            {report.model?.novelty_warning && (
              <p className="m-0 rounded-lg border p-3 text-sm" style={{ backgroundColor: "var(--review-bg)", borderColor: "var(--review-border)", color: "var(--review-ink)" }}>
                {t.result.noveltyWarning}
              </p>
            )}

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
              <div className="p-3 rounded-lg" style={{ backgroundColor: "var(--bg-subtle)" }}>
                <span className="block text-xs" style={{ color: "var(--ink-muted)" }}>Rule score</span>
                <strong className="font-mono-num">{report.score.rule_score}</strong>
              </div>
              <div className="p-3 rounded-lg" style={{ backgroundColor: "var(--bg-subtle)" }}>
                <span className="block text-xs" style={{ color: "var(--ink-muted)" }}>ML estimate</span>
                <strong className="font-mono-num">
                  {report.score.model_score_component !== null && report.score.model_score_component !== undefined
                    ? `${report.score.model_score_component}%`
                    : "n/a"}
                </strong>
              </div>
              <div className="p-3 rounded-lg" style={{ backgroundColor: "var(--bg-subtle)" }}>
                <span className="block text-xs" style={{ color: "var(--ink-muted)" }}>Explanation</span>
                <strong>{report.explanation.provider}</strong>
              </div>
              <div className="p-3 rounded-lg" style={{ backgroundColor: "var(--bg-subtle)" }}>
                <span className="block text-xs" style={{ color: "var(--ink-muted)" }}>Time</span>
                <strong className="font-mono-num">{report.duration_ms} ms</strong>
              </div>
            </div>

            {report.model?.available && report.model?.note && (
              <p className="m-0 text-xs" style={{ color: "var(--ink-secondary)" }}>
                <strong>ML note:</strong> {report.model.note}
              </p>
            )}
            <div className="text-xs font-mono-num break-all" style={{ color: "var(--ink-muted)" }}>
              Package: {report.package_name || "unknown"} · Version: {report.version_name || "n/a"} ·
              SHA-256: {report.validation?.sha256 || "n/a"}
            </div>
          </section>

          {/* Interactive ECharts in Expert view */}
          {expertMode && <ReportCharts report={report} />}

          {/* Evidence table */}
          <section className="card p-5">
            <h2 className="m-0 text-lg font-semibold mb-3">{t.result.evidenceHeading}</h2>
            {(report.findings ?? []).length === 0 ? (
              <p className="m-0 text-sm" style={{ color: "var(--ink-secondary)" }}>
                No rule findings triggered.
              </p>
            ) : (
              <div className="flex flex-col gap-3">
                {(report.findings ?? []).map((f) => (
                  <div
                    key={f.id}
                    className="rounded-lg border p-3.5"
                    style={{ borderColor: "var(--border-default)" }}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <strong>{f.title}</strong>
                      <span className="text-xs font-mono-num px-2 py-0.5 rounded-full" style={{ backgroundColor: "var(--bg-subtle)" }}>
                        {f.severity} · +{f.points} pts
                      </span>
                    </div>
                    <p className="m-0 mt-1 text-sm" style={{ color: "var(--ink-secondary)" }}>
                      {f.what_it_means}
                    </p>
                    <ul className="m-0 mt-2 pl-5 text-xs font-mono-num" style={{ color: "var(--ink-muted)" }}>
                      {(f.evidence ?? []).map((ev, i) => (
                        <li key={i}>{ev}</li>
                      ))}
                    </ul>
                    {f.source_citation && (
                      <p className="m-0 mt-1 text-xs" style={{ color: "var(--ink-muted)" }}>
                        Source: {f.source_citation}
                      </p>
                    )}
                    {f.lesson_id && (
                      <Link
                        to={`/help#lesson-${f.lesson_id}`}
                        className="text-xs font-semibold inline-block mt-1"
                        style={{ color: "var(--accent-action)" }}
                      >
                        {t.result.learnMore} →
                      </Link>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Deep static checks summary */}
          <section className="card p-5 text-sm flex flex-col gap-2">
            <h2 className="m-0 text-lg font-semibold">{t.result.deepHeading}</h2>
            <p className="m-0">
              <strong>Hidden payloads:</strong> {report.deep_analysis?.hidden_payloads_status ?? "not_run"} (
              {report.deep_analysis?.hidden_payloads?.length ?? 0} item(s))
            </p>
            <p className="m-0">
              <strong>Impersonation:</strong> {report.deep_analysis?.impersonation?.note ?? "not checked"}
            </p>
            <p className="m-0">
              <strong>Reachability:</strong> {report.deep_analysis?.reachability_status ?? "not_run"} (
              {report.deep_analysis?.reachable_paths?.length ?? 0} path(s))
            </p>
            <p className="m-0">
              <strong>Source-to-sink heuristic:</strong> {report.deep_analysis?.source_sink_status ?? "not_run"} (
              {report.deep_analysis?.source_sink_indicators?.length ?? 0} indicator(s))
            </p>
            <p className="m-0">
              <strong>Libraries:</strong> {report.deep_analysis?.libraries?.app_classes ?? 0} app classes /{" "}
              {report.deep_analysis?.libraries?.library_classes ?? 0} library classes
            </p>
            <p className="m-0 text-xs" style={{ color: "var(--ink-muted)" }}>
              <strong>Sandbox lab:</strong> {report.sandbox?.status ?? "did_not_run"} — {report.sandbox?.reason ?? "Disabled by default."}
            </p>
          </section>
        </div>
      )}
    </div>
  );
}
