import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState, type DragEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { fetchClaims, fetchHealth, fetchSamples, fetchScanDetail, uploadBatchScans, uploadScan } from "../api/client";
import { getMessages } from "../i18n";
import { useAppState } from "../components/AppContext";
import { BandIcon, getBandStyle, UploadIcon } from "../components/Icons";
import { getPlatform } from "../platform";

declare global {
  interface Window {
    VigilShare?: {
      getPendingInfo: () => string;
      clearPending: () => void;
      uploadPending: (serverBaseUrl: string, authToken: string, claimedType: string) => string;
    };
  }
}

interface PendingShare {
  name: string;
  sizeBytes: number;
}

const SPLIT_EXTS = [".apks", ".xapk", ".aab"];

export function CheckPage() {
  const navigate = useNavigate();
  const { expertMode, locale } = useAppState();
  const t = getMessages(locale);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const batchInputRef = useRef<HTMLInputElement>(null);

  const [dragging, setDragging] = useState(false);
  const [claimedType, setClaimedType] = useState("not_sure");
  const [pastedMessage, setPastedMessage] = useState("");
  const [showClaim, setShowClaim] = useState(false);
  const [busy, setBusy] = useState(false);
  const [stageLabel, setStageLabel] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [batchStatus, setBatchStatus] = useState<string | null>(null);
  const [pendingShare, setPendingShare] = useState<PendingShare | null>(null);

  const samplesQuery = useQuery({ queryKey: ["samples"], queryFn: fetchSamples });
  const claimsQuery = useQuery({ queryKey: ["claims"], queryFn: fetchClaims });
  const healthQuery = useQuery({ queryKey: ["health", getPlatform().getServerBaseUrl() || "localhost"], queryFn: fetchHealth });

  useEffect(() => {
    const readInitial = () => {
      try {
        const raw = window.VigilShare?.getPendingInfo();
        if (raw) setPendingShare(JSON.parse(raw) as PendingShare);
      } catch {
        // ignore malformed bridge JSON
      }
    };
    readInitial();
    const onShared = (ev: Event) => {
      const detail = (ev as CustomEvent<PendingShare>).detail;
      if (detail?.name) setPendingShare(detail);
    };
    const onSharedErr = (ev: Event) => {
      const detail = (ev as CustomEvent<{ message?: string }>).detail;
      setErrorMsg(detail?.message || "Could not read shared file.");
    };
    window.addEventListener("vigil-shared-apk", onShared);
    window.addEventListener("vigil-shared-apk-error", onSharedErr);
    return () => {
      window.removeEventListener("vigil-shared-apk", onShared);
      window.removeEventListener("vigil-shared-apk-error", onSharedErr);
    };
  }, []);

  async function confirmSharedUpload(): Promise<void> {
    if (!window.VigilShare || !pendingShare) return;
    setErrorMsg(null);
    setBusy(true);
    setStageLabel("Sending shared file safely to your computer...");
    try {
      const platform = getPlatform();
      const rawResp = window.VigilShare.uploadPending(
        platform.getServerBaseUrl() || "http://127.0.0.1:8000",
        platform.getAuthToken() || "",
        claimedType,
      );
      setPendingShare(null);
      const parsed = JSON.parse(rawResp) as { id?: string; error?: string };
      if (parsed.error || !parsed.id) throw new Error(parsed.error || "Shared upload failed.");
      await pollUntilDone(parsed.id);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not upload shared file.");
    } finally {
      setBusy(false);
    }
  }

  function cancelSharedUpload(): void {
    window.VigilShare?.clearPending();
    setPendingShare(null);
  }

  async function pollUntilDone(scanId: string): Promise<void> {
    for (let i = 0; i < 90; i++) {
      const detail = await fetchScanDetail(scanId);
      setStageLabel(detail.stage_label || t.check.scanningTitle);
      if (detail.status === "done") {
        navigate(`/result/${scanId}`);
        return;
      }
      if (detail.status === "failed") {
        throw new Error(detail.error_message || "Could not check this file.");
      }
      await new Promise((r) => setTimeout(r, 700));
    }
    throw new Error("Checking took too long. Open History to check the status.");
  }

  async function handleFile(file: File): Promise<void> {
    setErrorMsg(null);
    const lowerName = file.name.toLowerCase();
    if (SPLIT_EXTS.some((ext) => lowerName.endsWith(ext))) {
      setErrorMsg(
        "splitNotSupported" in t.check
          ? String(t.check.splitNotSupported)
          : "Not supported, not checked: split app bundles (.apks, .xapk, .aab) are not supported yet. Please choose a single standard .apk file.",
      );
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }
    setBusy(true);
    setStageLabel("Sending file safely to your computer...");
    try {
      const queued = await uploadScan(file, claimedType, pastedMessage);
      setStageLabel(queued.stage_label);
      await pollUntilDone(queued.id);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not check this file.");
    } finally {
      setBusy(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handleBatch(files: FileList): Promise<void> {
    setErrorMsg(null);
    setBatchStatus(null);
    setBusy(true);
    try {
      const list = Array.from(files).slice(0, 10);
      const queued = await uploadBatchScans(list, claimedType);
      setBatchStatus(`Queued ${queued.length} file(s). View progress and results in History.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Batch upload failed.");
    } finally {
      setBusy(false);
      if (batchInputRef.current) batchInputRef.current.value = "";
    }
  }

  function onDrop(e: DragEvent<HTMLDivElement>): void {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) void handleFile(file);
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="text-center">
        <h1 className="m-0 text-2xl sm:text-3xl font-bold" style={{ color: "var(--ink-primary)" }}>
          {t.check.title}
        </h1>
        <p className="m-0 mt-2 text-base mx-auto max-w-[58ch]" style={{ color: "var(--ink-secondary)" }}>
          {t.check.lead}
        </p>
      </div>

      {healthQuery.data && !healthQuery.data.model_available && (
        <div
          role="status"
          className="rounded-xl border p-3.5 text-sm"
          style={{
            backgroundColor: "var(--review-bg)",
            borderColor: "var(--review-border)",
            color: "var(--review-ink)",
          }}
        >
          <strong>Limited check: model not loaded.</strong> Checks still run using deterministic static rules only. Run{" "}
          <code>uv run python ml/download.py &amp;&amp; uv run python ml/prepare.py &amp;&amp; uv run python ml/train.py</code> to enable the model.
        </div>
      )}

      {pendingShare && (
        <div
          role="dialog"
          aria-label="Confirm shared app check"
          className="card p-5 border-2 flex flex-col gap-3"
          style={{ borderColor: "var(--accent-action)" }}
        >
          <p className="m-0 font-bold text-base">Ready to check shared file?</p>
          <p className="m-0 text-sm" style={{ color: "var(--ink-secondary)" }}>
            File: <strong>{pendingShare.name}</strong> ({(pendingShare.sizeBytes / 1024).toFixed(0)} KB). It will be sent to your computer for static checking and deleted afterwards — never installed.
          </p>
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={() => void confirmSharedUpload()} className="btn-primary px-5 text-sm">
              Check this file
            </button>
            <button type="button" onClick={cancelSharedUpload} className="btn-secondary px-5 text-sm">
              Cancel &amp; delete copy
            </button>
          </div>
        </div>
      )}

      {/* Main single calm upload card */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className="card p-6 sm:p-10 text-center flex flex-col items-center gap-4"
        style={{
          borderWidth: dragging ? "2px" : "1px",
          borderStyle: dragging ? "dashed" : "solid",
          borderColor: dragging ? "var(--accent-action)" : "var(--border-default)",
        }}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".apk,.apks,.xapk,.aab,application/vnd.android.package-archive"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) void handleFile(f);
          }}
        />

        {busy ? (
          <div className="py-4 flex flex-col items-center gap-3" role="status" aria-live="polite">
            <div
              className="w-10 h-10 rounded-full border-4 border-t-transparent animate-spin"
              style={{ borderColor: "var(--accent-action)", borderTopColor: "transparent" }}
            />
            <p className="m-0 font-semibold text-lg">{t.check.scanningTitle}</p>
            <p className="m-0 text-sm" style={{ color: "var(--ink-secondary)" }}>
              {stageLabel}
            </p>
            <p className="m-0 text-xs" style={{ color: "var(--ink-muted)" }}>
              {t.check.scanningNote}
            </p>
          </div>
        ) : (
          <>
            <span
              className="inline-flex items-center justify-center w-14 h-14 rounded-full"
              style={{ backgroundColor: "var(--bg-subtle)", color: "var(--accent-action)" }}
            >
              <UploadIcon className="w-7 h-7" />
            </span>

            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="btn-primary px-8 py-3 text-base w-full sm:w-auto min-h-[56px]"
            >
              {t.check.chooseButton}
            </button>

            <p className="m-0 text-sm" style={{ color: "var(--ink-muted)" }}>
              {t.check.dropHint}
            </p>

            {/* Optional Promise vs Proof prompt */}
            <div className="w-full max-w-lg text-center pt-1">
              <button
                type="button"
                onClick={() => setShowClaim((p) => !p)}
                aria-expanded={showClaim}
                className="text-sm font-semibold underline bg-transparent border-0 cursor-pointer min-h-[48px] px-2"
                style={{ color: "var(--accent-action)" }}
              >
                {t.check.claimHeading} {showClaim ? "▲" : "▼"}
              </button>

              {showClaim && (
                <div
                  className="mt-2 p-4 rounded-xl border flex flex-col gap-3 text-left"
                  style={{
                    backgroundColor: "var(--bg-subtle)",
                    borderColor: "var(--border-default)",
                  }}
                >
                  <p className="m-0 text-sm" style={{ color: "var(--ink-secondary)" }}>
                    {t.check.claimHelp}
                  </p>
                  <select
                    value={claimedType}
                    onChange={(e) => setClaimedType(e.target.value)}
                    aria-label={t.check.claimHeading}
                    className="w-full min-h-[48px] rounded-lg border px-3 text-sm"
                    style={{
                      backgroundColor: "var(--bg-surface)",
                      borderColor: "var(--border-strong)",
                      color: "var(--ink-primary)",
                    }}
                  >
                    {(claimsQuery.data ?? [{ id: "not_sure", label: "Not sure" }]).map((opt) => (
                      <option key={opt.id} value={opt.id}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                  <label className="text-xs font-semibold" style={{ color: "var(--ink-secondary)" }}>
                    {t.check.pasteLabel}
                    <textarea
                      value={pastedMessage}
                      onChange={(e) => setPastedMessage(e.target.value)}
                      placeholder={t.check.pastePlaceholder}
                      rows={2}
                      className="mt-1 w-full rounded-lg border p-2 text-sm font-normal"
                      style={{
                        backgroundColor: "var(--bg-surface)",
                        borderColor: "var(--border-default)",
                        color: "var(--ink-primary)",
                      }}
                    />
                  </label>
                </div>
              )}
            </div>

            {expertMode && (
              <div className="pt-2">
                <input
                  ref={batchInputRef}
                  type="file"
                  multiple
                  accept=".apk,application/vnd.android.package-archive"
                  className="hidden"
                  onChange={(e) => {
                    if (e.target.files?.length) void handleBatch(e.target.files);
                  }}
                />
                <button
                  type="button"
                  onClick={() => batchInputRef.current?.click()}
                  className="btn-secondary px-5 text-sm"
                >
                  {t.check.batchLabel}
                </button>
              </div>
            )}
          </>
        )}
      </div>

      {errorMsg && (
        <div
          role="alert"
          className="rounded-xl border p-4"
          style={{
            backgroundColor: "var(--high-bg)",
            borderColor: "var(--high-border)",
            color: "var(--high-ink)",
          }}
        >
          <p className="m-0 font-semibold">{t.check.errorTitle}</p>
          <p className="m-0 mt-1 text-sm">{errorMsg}</p>
          <button
            type="button"
            onClick={() => setErrorMsg(null)}
            className="btn-secondary mt-3 px-4 text-sm"
          >
            {t.check.tryAnother}
          </button>
        </div>
      )}

      {batchStatus && (
        <div
          role="status"
          className="rounded-xl border p-4 flex flex-wrap items-center justify-between gap-2"
          style={{
            backgroundColor: "var(--ok-bg)",
            borderColor: "var(--ok-border)",
            color: "var(--ok-ink)",
          }}
        >
          <p className="m-0 text-sm font-semibold">{batchStatus}</p>
          <Link to="/history" className="btn-secondary px-4 inline-flex items-center no-underline text-sm">
            Open History
          </Link>
        </div>
      )}

      {/* Labelled synthetic samples */}
      <section aria-labelledby="samples-heading" className="flex flex-col gap-3">
        <div>
          <h2 id="samples-heading" className="m-0 text-lg font-semibold">
            {t.check.samplesTitle}
          </h2>
          <p className="m-0 text-sm" style={{ color: "var(--ink-secondary)" }}>
            {t.check.samplesLead}
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {(samplesQuery.data ?? []).map((sample) => {
            const st = getBandStyle(sample.band);
            return (
              <Link
                key={sample.id}
                to={`/result/${sample.id}`}
                className="card p-4 no-underline flex flex-col gap-2 hover:shadow-sm transition-shadow"
                style={{ color: "var(--ink-primary)" }}
              >
                <div className="flex flex-wrap items-center justify-between gap-1.5">
                  <span
                    className="text-xs font-semibold px-2 py-0.5 rounded-full border shrink-0"
                    style={{
                      backgroundColor: "var(--sample-bg)",
                      borderColor: "var(--sample-border)",
                      color: "var(--sample-ink)",
                    }}
                  >
                    {t.check.sampleBadge}
                  </span>
                  <span
                    className="inline-flex items-center gap-1 text-xs font-semibold leading-tight"
                    style={{ color: st.ink }}
                  >
                    <BandIcon band={sample.band} className="w-4 h-4 shrink-0" />
                    <span>{sample.band}</span>
                  </span>
                </div>
                <strong className="text-sm leading-snug">{sample.title}</strong>
                <span className="text-xs" style={{ color: "var(--ink-secondary)" }}>
                  {sample.description}
                </span>
              </Link>
            );
          })}
        </div>
      </section>
    </div>
  );
}
