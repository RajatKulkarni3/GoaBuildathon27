import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { createPairingCode, exchangePairingCode, revokePairingToken } from "../api/client";
import { QrCodeSvg } from "../components/QrCodeSvg";
import { getMessages } from "../i18n";
import { getPlatform } from "../platform";

const t = getMessages("en");

export function ConnectionPage() {
  const platform = getPlatform();
  const qc = useQueryClient();
  const [serverUrl, setServerUrl] = useState(platform.getServerBaseUrl() || "");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [pairingCode, setPairingCode] = useState<string | null>(null);
  const [codeExpires, setCodeExpires] = useState<string | null>(null);
  const [enterCode, setEnterCode] = useState("");
  const [tokenId, setTokenId] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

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

  async function onExchangeCode(): Promise<void> {
    setErrMsg(null);
    try {
      const res = await exchangePairingCode(enterCode, platform.isNative ? "Android phone" : "Web client");
      platform.setAuthToken(res.token);
      setTokenId(res.token_id);
      setEnterCode("");
      setStatusMsg("Paired successfully. Trusted Wi-Fi networks only.");
    } catch (e) {
      setErrMsg(e instanceof Error ? e.message : "Pairing failed.");
    }
  }

  async function onRevoke(): Promise<void> {
    setErrMsg(null);
    try {
      if (tokenId) await revokePairingToken(tokenId);
      platform.setAuthToken(null);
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
        <h2 className="m-0 text-lg font-semibold">Wi-Fi mode (unsupported on Android; local/desktop testing only)</h2>
        <p className="m-0 text-sm">
          <strong>Android Wi-Fi mode is currently unsupported</strong> because cleartext LAN traffic is deliberately blocked in Android&apos;s network security config (localhost/127.0.0.1 only). Use <strong>USB mode</strong> on Android. {t.connect.wifiWarning}
        </p>

        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => void onCreateCode()} className="btn-secondary px-4 text-sm">
            {t.connect.createCode}
          </button>
          {platform.getAuthToken() && (
            <button type="button" onClick={() => void onRevoke()} className="btn-secondary px-4 text-sm">
              {t.connect.revokeBtn}
            </button>
          )}
        </div>

        {pairingCode && (
          <div
            className="rounded-lg border p-4 text-sm flex flex-col sm:flex-row items-start sm:items-center gap-4"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-default)",
              color: "var(--ink-primary)",
            }}
          >
            <QrCodeSvg value={pairingCode} size={148} label="Single-use Wi-Fi pairing QR code" />
            <div>
              <p className="m-0 text-xs" style={{ color: "var(--ink-muted)" }}>
                Single-use code (expires {codeExpires ? new Date(codeExpires).toLocaleTimeString() : "soon"}):
              </p>
              <p className="m-0 mt-1 font-mono-num text-xl font-bold tracking-wider">{pairingCode}</p>
              <p className="m-0 mt-1 text-xs" style={{ color: "var(--ink-muted)" }}>
                Scan locally or enter this text code as a fallback.
              </p>
            </div>
          </div>
        )}

        <div className="flex flex-wrap gap-2 items-end pt-1">
          <label className="text-xs font-semibold flex-1 min-w-[200px]">
            {t.connect.exchangeTitle}
            <input
              type="text"
              value={enterCode}
              onChange={(e) => setEnterCode(e.target.value)}
              placeholder="123456-..."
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
