import { getPlatform } from "../platform";
import type { components } from "./schema";

export type HealthStatus = components["schemas"]["HealthResponse"];
export type ScanSummary = components["schemas"]["ScanSummary"];
export type ScanListResponse = components["schemas"]["ScanListResponse"];
export type ScanDetailResponse = components["schemas"]["ScanDetailResponse"];
export type AnalysisReport = components["schemas"]["AnalysisReport"];
export type SampleSummary = components["schemas"]["SampleSummary"];
export type ClaimOption = components["schemas"]["ClaimOption"];
export type LessonItem = components["schemas"]["LessonItem"];
export type HelplineResponse = components["schemas"]["HelplineResponse"];
export type AnalyticsResponse = components["schemas"]["AnalyticsResponse"];
export type ModelInfoResponse = components["schemas"]["ModelInfoResponse"];
export type PairingCreateResponse = components["schemas"]["PairingCreateResponse"];
export type PairingExchangeResponse = components["schemas"]["PairingExchangeResponse"];

function authHeaders(extra?: Record<string, string>): Record<string, string> {
  const headers: Record<string, string> = { Accept: "application/json", ...extra };
  const token = getPlatform().getAuthToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

function apiUrl(path: string): string {
  return `${getPlatform().getServerBaseUrl()}${path}`;
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(apiUrl(path), {
    ...init,
    headers: authHeaders(init?.headers as Record<string, string> | undefined),
  });
  if (!response.ok) {
    let detail = `Server returned ${response.status}`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export const fetchHealth = (): Promise<HealthStatus> => fetchJson<HealthStatus>("/health");
export const fetchSamples = (): Promise<SampleSummary[]> => fetchJson<SampleSummary[]>("/api/samples");
export const fetchClaims = (): Promise<ClaimOption[]> => fetchJson<ClaimOption[]>("/api/claims");
export const fetchLessons = (): Promise<LessonItem[]> => fetchJson<LessonItem[]>("/api/lessons");
export const fetchHelpline = (country = "IN"): Promise<HelplineResponse> =>
  fetchJson<HelplineResponse>(`/api/helplines?country=${encodeURIComponent(country)}`);
export const fetchAnalytics = (): Promise<AnalyticsResponse> => fetchJson<AnalyticsResponse>("/api/analytics");
export const fetchModelInfo = (): Promise<ModelInfoResponse> => fetchJson<ModelInfoResponse>("/api/model");

export const fetchScans = (q?: string, band?: string): Promise<ScanListResponse> => {
  const params = new URLSearchParams();
  if (q?.trim()) params.set("q", q.trim());
  if (band?.trim()) params.set("band", band.trim());
  const qs = params.toString();
  return fetchJson<ScanListResponse>(`/api/scans${qs ? `?${qs}` : ""}`);
};

export const fetchScanDetail = (scanId: string): Promise<ScanDetailResponse> =>
  fetchJson<ScanDetailResponse>(`/api/scans/${encodeURIComponent(scanId)}`);

export async function uploadScan(
  file: File,
  claimedType: string,
  pastedMessage?: string,
): Promise<ScanSummary> {
  const form = new FormData();
  form.append("file", file);
  form.append("claimed_type", claimedType || "not_sure");
  if (pastedMessage?.trim()) form.append("pasted_message", pastedMessage.trim());
  const response = await fetch(apiUrl("/api/scans"), {
    method: "POST",
    body: form,
    headers: authHeaders(),
  });
  if (!response.ok) {
    let detail = `Upload failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return (await response.json()) as ScanSummary;
}

export async function uploadBatchScans(files: File[], claimedType: string): Promise<ScanSummary[]> {
  const form = new FormData();
  for (const f of files.slice(0, 10)) form.append("files", f);
  form.append("claimed_type", claimedType || "not_sure");
  const response = await fetch(apiUrl("/api/scans/batch"), {
    method: "POST",
    body: form,
    headers: authHeaders(),
  });
  if (!response.ok) throw new Error(`Batch upload failed (${response.status})`);
  return (await response.json()) as ScanSummary[];
}

export async function deleteScan(scanId: string): Promise<void> {
  const response = await fetch(apiUrl(`/api/scans/${encodeURIComponent(scanId)}`), {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (!response.ok && response.status !== 204) throw new Error(`Delete failed (${response.status})`);
}

export function getExportUrl(scanId: string, format: "json" | "html"): string {
  return apiUrl(`/api/scans/${encodeURIComponent(scanId)}/export?format=${format}`);
}

export async function downloadExport(scanId: string, format: "json" | "html"): Promise<void> {
  const response = await fetch(getExportUrl(scanId, format), {
    headers: authHeaders({ Accept: format === "html" ? "text/html" : "application/json" }),
  });
  if (!response.ok) {
    let detail = `Export failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  try {
    if (format === "html") {
      const opened = window.open(objectUrl, "_blank", "noopener,noreferrer");
      if (!opened) {
        const a = document.createElement("a");
        a.href = objectUrl;
        a.download = `vigil-report-${scanId.slice(0, 16)}.html`;
        document.body.appendChild(a);
        a.click();
        a.remove();
      }
      setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
    } else {
      const a = document.createElement("a");
      a.href = objectUrl;
      a.download = `vigil-report-${scanId.slice(0, 16)}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(objectUrl);
    }
  } catch {
    URL.revokeObjectURL(objectUrl);
  }
}

export const createPairingCode = (): Promise<PairingCreateResponse> =>
  fetchJson<PairingCreateResponse>("/api/pairing/create", { method: "POST" });

export const exchangePairingCode = (
  code: string,
  deviceLabel = "Android phone",
): Promise<PairingExchangeResponse> =>
  fetchJson<PairingExchangeResponse>("/api/pairing/exchange", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, device_label: deviceLabel }),
  });

export const revokePairingToken = (tokenId: string): Promise<{ revoked: boolean }> =>
  fetchJson<{ revoked: boolean }>("/api/pairing/revoke", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token_id: tokenId }),
  });
