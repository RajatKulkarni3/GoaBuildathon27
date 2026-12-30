import { useQueryClient } from "@tanstack/react-query";
import QRCode from "qrcode";
import { useEffect, useRef, useState } from "react";

import { createPairingCode, exchangePairingCode, revokePairingToken } from "../api/client";
import { getMessages } from "../i18n";
import { getPlatform } from "../platform";

const t = getMessages("en");

interface BarcodeDetectorLike {
  detect(source: HTMLVideoElement): Promise<{ rawValue?: string }[]>;
}

interface ParsedPairingPayload {
  url?: string;
  code: string;
}

function parsePairingInput(raw: string): ParsedPairingPayload {
  const trimmed = raw.trim();
  if (!trimmed) return { code: "" };
  if (trimmed.startsWith("{")) {
    try {
      const obj = JSON.parse(trimmed) as { url?: unknown; code?: unknown };
      if (typeof obj.code === "string" && obj.code.trim()) {
        return {
          url: typeof obj.url === "string" && obj.url.trim() ? obj.url.trim() : undefined,
          code: obj.code.trim(),
        };
      }
    } catch {
      // fall through to raw code
    }
  }
  return { code: trimmed };
}

export function ConnectionPage() {
  const platform = getPlatform();
  const qc = useQueryClient();
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const scanTimerRef = useRef<number | null>(null);

  const [serverUrl, setServerUrl] = useState(platform.getServerBaseUrl() || "");
  const [qrAdvertiseUrl, setQrAdvertiseUrl] = useState(
    platform.getServerBaseUrl() || (typeof window !== "undefined" ? window.location.origin : "http://127.0.0.1:8000"),
  );
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [pairingCode, setPairingCode] = useState<string | null>(null);
  const [qrDataUrl, setQrDataUrl] = useState<string | null>(null);
  const [codeExpires, setCodeExpires] = useState<string | null>(null);
  const [enterCode, setEnterCode] = useState("");
  const [scanningQr, setScanningQr] = useState(false);
  const [tokenId, setTokenId] = useState<string | null>(platform.getAuthTokenId());
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const qrPayload = pairingCode
    ? JSON.stringify({
        url: qrAdvertiseUrl.trim().replace(/\/+$/, ""),
        code: pairingCode,
      })
    : "";

  useEffect(() => {
    if (!qrPayload) {
      setQrDataUrl(null);
      return;
    }
    let cancelled = false;
    void QRCode.toDataURL(qrPayload, { width: 220, margin: 2, errorCorrectionLevel: "M" })
      .then((url) => {
        if (!cancelled) setQrDataUrl(url);
      })
      .catch(() => {
        if (!cancelled) setQrDataUrl(null);
      });
    return () => {
      cancelled = true;
    };
  }, [qrPayload]);

  function stopQrScanner(): void {
    if (scanTimerRef.current !== null) {
      window.clearInterval(scanTimerRef.current);
      scanTimerRef.current = null;
    }
    if (streamRef.current) {
      for (const track of streamRef.current.getTracks()) track.stop();
      streamRef.current = null;
    }
    setScanningQr(false);
  }

  useEffect(() => () => stopQrScanner(), []);

  async function saveAddress(): Promise<void> {
    platform.setServerBaseUrl(serverUrl);
    setStatusMsg(`Saved server address: ${serverUrl.trim() || "same-origin (localhost)"}`);
    await qc.invalidateQueries({ queryKey: ["health"] });
  }

  async function resetUsb(): Promise<void> {
    const next = platform.isNative ? "http://127.0.0.1:8000" : "";
    setServerUrl(next);
    platform.setServerBaseUrl(next);
    setStatusMsg("Reset to USB / localhost default.");
    await qc.invalidateQueries({ queryKey: ["health"] });
  }

  async function onCreateCode(): Promise<void> {
    setErrMsg(null);
    try {
      const res = await createPairingCode();
      setPairingCode(res.code);
      setCodeExpires(res.expires_at);
    } catch (e) {
      setErrMsg(e instanceof Error ? e.message : "Could not create pairing code.");
    }
  }

  async function onExchangeCode(rawOverride?: string): Promise<void> {
    setErrMsg(null);
    const parsed = parsePairingInput(rawOverride ?? enterCode);
    if (!parsed.code) {
      setErrMsg("Enter a pairing code or paste the QR text.");
      return;
    }
    try {
      if (parsed.url) {
        const cleaned = parsed.url.replace(/\/+$/, "");
        setServerUrl(cleaned);
        platform.setServerBaseUrl(cleaned);
      }
      const res = await exchangePairingCode(parsed.code, platform.isNative ? "Android phone" : "Web client");
      platform.setAuthToken(res.token);
      platform.setAuthTokenId(res.token_id);
      setTokenId(res.token_id);
      setEnterCode("");
      setStatusMsg("Paired successfully. Trusted Wi-Fi networks only.");
      await qc.invalidateQueries({ queryKey: ["health"] });
    } catch (e) {
      setErrMsg(e instanceof Error ? e.message : "Pairing failed.");
    }
  }

  async function startQrScanner(): Promise<void> {
    setErrMsg(null);
    const DetectorCtor = (
      window as unknown as { BarcodeDetector?: new (opts: { formats: string[] }) => BarcodeDetectorLike }
    ).BarcodeDetector;
    if (!DetectorCtor || !navigator.mediaDevices?.getUserMedia) {
      setErrMsg("Camera QR scanning is not available in this browser/WebView. Paste the QR text or pairing code below instead.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" },
      });
      streamRef.current = stream;
      setScanningQr(true);
      const detector = new DetectorCtor({ formats: ["qr_code"] });
      window.setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          void videoRef.current.play();
        }
      }, 50);
      scanTimerRef.current = window.setInterval(() => {
        const video = videoRef.current;
        if (!video || video.readyState < 2) return;
        void detector
          .detect(video)
          .then((codes) => {
            const raw = codes?.[0]?.rawValue;
            if (raw) {
              stopQrScanner();
              setEnterCode(raw);
              void onExchangeCode(raw);
            }
          })
          .catch(() => {
            // keep scanning
          });
      }, 350);
    } catch {
      stopQrScanner();
      setErrMsg("Camera permission denied or unavailable. Paste the QR text or pairing code below instead.");
    }
  }

  async function onRevoke(): Promise<void> {
    setErrMsg(null);
    try {
      if (tokenId) await revokePairingToken(tokenId);
      platform.setAuthToken(null);
      platform.setAuthTokenId(null);
      setTokenId(null);
      setStatusMsg("Token revoked and removed from this device.");
    } catch (e) {
      setErrMsg(e instanceof Error ? e.message : "Could not revoke token.");
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h1 className="m-0 text-2xl font-bold">{t.connect.title}</h1>
        <p className="m-0 mt-1 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {t.connect.intro}
        </p>
      </div>

      {/* Server Address */}
      <section className="card p-5 flex flex-col gap-3">
        <label className="text-sm font-semibold">
          {t.connect.serverUrlLabel}
          <input
            type="url"
            value={serverUrl}
            onChange={(e) => setServerUrl(e.target.value)}
            placeholder="http://127.0.0.1:8000"
            className="mt-1 w-full min-h-[48px] rounded-lg border px-3 text-sm font-mono-num font-normal"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-strong)",
              color: "var(--ink-primary)",
            }}
          />
        </label>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => void saveAddress()} className="btn-primary px-5 text-sm">
            {t.connect.saveUrl}
          </button>
          <button type="button" onClick={() => void resetUsb()} className="btn-secondary px-5 text-sm">
            {t.connect.resetUsb}
          </button>
        </div>
        {statusMsg && (
          <p className="m-0 text-sm font-medium" style={{ color: "var(--ok-ink)" }}>
            {statusMsg}
          </p>
        )}
      </section>

      {/* USB mode guidance */}
      <section className="card p-5">
        <h2 className="m-0 text-lg font-semibold">{t.connect.usbTitle}</h2>
        <p className="m-0 mt-1 text-sm" style={{ color: "var(--ink-secondary)" }}>
          {t.connect.usbBody}
        </p>
      </section>

      {/* Opt-in Wi-Fi pairing */}
      <section
        className="rounded-xl border p-5 flex flex-col gap-3"
        style={{
          backgroundColor: "var(--review-bg)",
          borderColor: "var(--review-border)",
          color: "var(--review-ink)",
        }}
      >
        <h2 className="m-0 text-lg font-semibold">{t.connect.wifiTitle}</h2>
        <p className="m-0 text-sm">{t.connect.wifiWarning}</p>

        <label className="text-xs font-semibold">
          Computer LAN URL encoded in QR (e.g. http://192.168.1.50:8000)
          <input
            type="url"
            value={qrAdvertiseUrl}
            onChange={(e) => setQrAdvertiseUrl(e.target.value)}
            placeholder="http://192.168.1.50:8000"
            className="mt-1 w-full min-h-[48px] rounded-lg border px-3 text-sm font-mono-num font-normal"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-strong)",
              color: "var(--ink-primary)",
            }}
          />
        </label>

        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => void onCreateCode()} className="btn-secondary px-4 text-sm">
            {t.connect.createCode}
          </button>
          {!scanningQr ? (
            <button type="button" onClick={() => void startQrScanner()} className="btn-secondary px-4 text-sm">
              Scan pairing QR
            </button>
          ) : (
            <button type="button" onClick={stopQrScanner} className="btn-secondary px-4 text-sm">
              Stop camera
            </button>
          )}
          {platform.getAuthToken() && (
            <button type="button" onClick={() => void onRevoke()} className="btn-secondary px-4 text-sm">
              {t.connect.revokeBtn}
            </button>
          )}
        </div>

        {scanningQr && (
          <div className="rounded-lg overflow-hidden border max-w-xs" style={{ borderColor: "var(--border-strong)" }}>
            <video ref={videoRef} className="w-full h-auto block" playsInline muted />
          </div>
        )}

        {pairingCode && (
          <div
            className="rounded-lg border p-4 text-sm flex flex-col sm:flex-row items-center gap-4"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-default)",
              color: "var(--ink-primary)",
            }}
          >
            {qrDataUrl && (
              <img
                src={qrDataUrl}
                alt="Single-use Wi-Fi pairing QR code"
                width={180}
                height={180}
                className="rounded-md border shrink-0"
                style={{ borderColor: "var(--border-default)" }}
              />
            )}
            <div className="flex flex-col gap-1 break-all">
              <p className="m-0 text-xs" style={{ color: "var(--ink-muted)" }}>
                Single-use code (expires {codeExpires ? new Date(codeExpires).toLocaleTimeString() : "soon"}):
              </p>
              <p className="m-0 font-mono-num text-xl font-bold tracking-wider">{pairingCode}</p>
              <p className="m-0 mt-1 text-xs font-mono-num" style={{ color: "var(--ink-secondary)" }}>
                QR payload: {qrPayload}
              </p>
            </div>
          </div>
        )}

        <div className="flex flex-wrap gap-2 items-end pt-1">
          <label className="text-xs font-semibold flex-1 min-w-[200px]">
            {t.connect.exchangeTitle} (code or pasted QR JSON)
            <input
              type="text"
              value={enterCode}
              onChange={(e) => setEnterCode(e.target.value)}
              placeholder='123456-... or {"url":"http://192.168.1.50:8000","code":"..."}'
              className="mt-1 w-full min-h-[48px] rounded-lg border px-3 text-sm font-mono-num font-normal"
              style={{
                backgroundColor: "var(--bg-surface)",
                borderColor: "var(--border-strong)",
                color: "var(--ink-primary)",
              }}
            />
          </label>
          <button
            type="button"
            onClick={() => void onExchangeCode()}
            disabled={!enterCode.trim()}
            className="btn-primary px-5 text-sm"
          >
            {t.connect.exchangeBtn}
          </button>
        </div>

        {errMsg && (
          <p className="m-0 text-sm font-semibold" style={{ color: "var(--high-ink)" }}>
            {errMsg}
          </p>
        )}
      </section>
    </div>
  );
}
