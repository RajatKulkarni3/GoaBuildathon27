import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState, type DragEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { fetchClaims, fetchHealth, fetchSamples, fetchScanDetail, uploadBatchScans, uploadScan } from "../api/client";
import { getMessages } from "../i18n";
import { useAppState } from "../components/AppContext";
import { BandIcon, getBandStyle, UploadIcon } from "../components/Icons";
import { getPlatform, type PendingSharedApk } from "../platform";


const SPLIT_EXTS = [".apks", ".xapk", ".aab"];
const MAX_UPLOAD_BYTES = 100 * 1024 * 1024;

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
  const [retryFile, setRetryFile] = useState<File | null>(null);
  const [batchStatus, setBatchStatus] = useState<string | null>(null);
  const [pendingShare, setPendingShare] = useState<PendingSharedApk | null>(null);

  const samplesQuery = useQuery({ queryKey: ["samples"], queryFn: fetchSamples });
  const claimsQuery = useQuery({ queryKey: ["claims"], queryFn: fetchClaims });
  const healthQuery = useQuery({ queryKey: ["health", getPlatform().getServerBaseUrl() || "localhost"], queryFn: fetchHealth });


  useEffect(() => {
    const platform = getPlatform();
    if (!platform.isNative) return;
    let active = true;
    let unsubscribe: (() => void) | null = null;

    const applyShare = (info: PendingSharedApk) => {
      if (!active) return;
      if (info.error) {
        setErrorMsg(info.error);
        setPendingShare(null);
      } else if (info.pending) {
        setErrorMsg(null);
        setPendingShare(info);
      }
    };

    void platform.getPendingShare().then(applyShare);
    void platform.onSharedApkReceived(applyShare).then((fn) => {
      if (active) unsubscribe = fn;
      else fn();
    });

    return () => {
      active = false;
      unsubscribe?.();
    };
  }, []);

  async function handleConfirmPendingShare(): Promise<void> {
    if (!pendingShare?.pending) return;
    setErrorMsg(null);
    setBusy(true);
    setStageLabel("Sending shared file safely to your computer...");
    try {
      const queued = await getPlatform().uploadPendingShare(claimedType, pastedMessage);
      setPendingShare(null);
      setStageLabel(queued.stage_label || t.check.scanningTitle);
      await pollUntilDone(queued.id);
    } catch (err) {
      setPendingShare(null);
      setErrorMsg(err instanceof Error ? err.message : "Could not check the shared file.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDiscardPendingShare(): Promise<void> {
    await getPlatform().discardPendingShare();
    setPendingShare(null);
  }

  async function pollUntilDone(scanId: string): Promise<void> {
    for (let i = 0; i < 130; i++) {
      const detail = await fetchScanDetail(scanId);
      setStageLabel(detail.stage_label || t.check.scanningTitle);
      if (detail.status === "done") {
        navigate(`/result/${scanId}`);
        return;
      }
      if (detail.status === "failed") {
        throw new Error(detail.error_message || "Could not check this file.");
      }
      await new Promise((r) => setTimeout(r, 750));
    }
    throw new Error("Checking took too long. Open History to check the status.");
  }

  async function handleFile(file: File): Promise<void> {
    setErrorMsg(null);
    setRetryFile(null);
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
    if (file.size > MAX_UPLOAD_BYTES) {
      setErrorMsg(
        `This file is ${(file.size / (1024 * 1024)).toFixed(1)} MB, which is over the 100 MB limit. Nothing was uploaded or installed.`,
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
      setRetryFile(file);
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

      {/* Incoming Android Share-to-Scan confirmation card */}
      {pendingShare?.pending && !busy && (
        <section
          role="region"
          aria-label="Shared app waiting to be checked"
          className="rounded-xl border-2 p-5 flex flex-col gap-3"
          style={{
            backgroundColor: "var(--review-bg)",
            borderColor: "var(--review-border)",
            color: "var(--review-ink)",
          }}
        >
          <div>
            <p className="m-0 font-bold text-base">Shared app ready to check</p>
            <p className="m-0 mt-1 text-sm">
              <strong>{pendingShare.filename || "shared.apk"}</strong>
              {pendingShare.sizeBytes
                ? ` (${(pendingShare.sizeBytes / (1024 * 1024)).toFixed(2)} MB)`
                : ""}
              . Nothing will be installed or opened on your phone. The temporary copy is deleted right after uploading.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => void handleConfirmPendingShare()}
              className="btn-primary px-5 text-sm"
            >
              Check this app
            </button>
            <button
              type="button"
              onClick={() => void handleDiscardPendingShare()}
              className="btn-secondary px-5 text-sm"
            >
              Cancel and delete copy
            </button>
          </div>
        </section>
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
          <div className="mt-3 flex flex-wrap gap-2">
            {retryFile && (
              <button
                type="button"
                onClick={() => void handleFile(retryFile)}
                className="btn-primary px-4 text-sm"
              >
                Retry
              </button>
            )}
            <button
              type="button"
              onClick={() => {
                setErrorMsg(null);
                setRetryFile(null);
              }}
              className="btn-secondary px-4 text-sm"
            >
              {t.check.tryAnother}
            </button>
          </div>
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
