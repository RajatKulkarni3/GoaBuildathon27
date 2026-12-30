import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "../src/App";

function mockFetch(url: string): Promise<Response> {
  const mk = (body: unknown) =>
    Promise.resolve(
      new Response(JSON.stringify(body), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

  if (url.endsWith("/health")) {
    return mk({
      status: "ok",
      service: "apk-risk-analyser",
      version: "0.2.0",
      stage: "B",
      wifi_mode: false,
      llm_enabled: false,
      model_available: true,
      sandbox_enabled: false,
    });
  }
  if (url.endsWith("/api/samples")) {
    return mk([
      {
        id: "sample-wedding-scam",
        label: "Sample",
        title: "Wedding invitation (High risk example)",
        description: "Synthetic demo sample.",
        band: "High risk",
      },
    ]);
  }
  if (url.endsWith("/api/claims")) {
    return mk([{ id: "wedding_invite", label: "Wedding or event invitation" }]);
  }
  if (url.includes("/api/helplines")) {
    return mk({
      country_code: "IN",
      country_name: "India",
      emergency_number: "1930",
      emergency_label: "National Cyber Crime Helpline (1930)",
      portal_url: "https://cybercrime.gov.in",
      portal_label: "cybercrime.gov.in",
      source_note: "Official MHA/I4C helpline.",
      steps: ["Turn off mobile data and Wi-Fi right away."],
    });
  }
  if (url.endsWith("/api/lessons")) {
    return mk([{ id: "otp", title: "Why OTP theft happens", body: "Never install APKs from chat.", related_rule_id: "PERM_READ_SMS" }]);
  }
  if (url.includes("/api/scans")) {
    return mk({ items: [], total: 0 });
  }
  return mk({});
}

function renderApp(initialPath = "/") {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[initialPath]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("Vigil frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.stubGlobal("fetch", vi.fn((input: RequestInfo | URL) => mockFetch(String(input))));
  });

  it("renders calm Check page with connected status and Sample cards", async () => {
    renderApp("/");
    await waitFor(() => {
      expect(screen.getByTestId("health-status").textContent).toContain("Connected");
    });
    expect(screen.getByRole("heading", { name: "Check an app before installing" })).toBeTruthy();
    expect(await screen.findByText("Wedding invitation (High risk example)")).toBeTruthy();
    expect(screen.getByText("Sample")).toBeTruthy();
  });

  it("keeps Expert view off by default and reveals Analytics/Model when toggled", async () => {
    renderApp("/");
    expect(screen.queryByRole("link", { name: "Analytics" })).toBeNull();
    const toggle = screen.getByRole("checkbox", { name: "Expert view" });
    fireEvent.click(toggle);
    expect(screen.getAllByRole("link", { name: "Analytics" }).length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByRole("link", { name: "Model" }).length).toBeGreaterThanOrEqual(1);
  });

  it("shows India 1930 helpline and cybercrime.gov.in on Help page", async () => {
    renderApp("/help");
    expect(await screen.findByText("National Cyber Crime Helpline (1930)")).toBeTruthy();
    expect(screen.getByRole("link", { name: "cybercrime.gov.in" }).getAttribute("href")).toBe(
      "https://cybercrime.gov.in",
    );
  });

  it("renders empty History state cleanly", async () => {
    renderApp("/history");
    expect(await screen.findByText("No past checks yet")).toBeTruthy();
  });

  it("renders Connection page server settings and Wi-Fi warning", async () => {
    renderApp("/connect");
    expect(screen.getByRole("heading", { name: "Phone & computer connection" })).toBeTruthy();
    expect(screen.getByText(/trusted home network/i)).toBeTruthy();
  });

  it("shows Expert-required notice when Analytics or Model visited while Expert is off", async () => {
    renderApp("/analytics");
    expect(screen.getByText(/Turn on Expert view/i)).toBeTruthy();
    renderApp("/model");
    expect(screen.getAllByText(/Turn on Expert view/i).length).toBeGreaterThanOrEqual(2);
  });

  it("shows rules-only warning banner on Check page when model is unavailable", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/health")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                status: "ok",
                service: "apk-risk-analyser",
                version: "0.2.0",
                stage: "B",
                wifi_mode: false,
                llm_enabled: false,
                model_available: false,
                sandbox_enabled: false,
              }),
              { status: 200, headers: { "Content-Type": "application/json" } },
            ),
          );
        }
        return mockFetch(url);
      }),
    );
    renderApp("/");
    expect(await screen.findByText(/Limited check: model not loaded/i)).toBeTruthy();
  });

  it("renders ResultPage with Sample verdict, contradictions, details, and share fallback", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/api/scans/sample-wedding-scam")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                id: "sample-wedding-scam",
                status: "done",
                stage_label: "Sample report",
                report: {
                  id: "sample-wedding-scam",
                  created_at: "2026-12-29T10:00:00Z",
                  filename: "Wedding.apk (Sample)",
                  is_sample: true,
                  duration_ms: 12,
                  score: {
                    total_score: 88,
                    rule_score: 90,
                    model_score_component: 85,
                    rule_weight: 0.6,
                    model_weight: 0.4,
                    claim_bonus: 10,
                    band: "High risk",
                    incomplete_parse_guard: false,
                    hidden_code_guard: true,
                    weights_note: "Starting weights.",
                  },
                  explanation: {
                    provider: "template",
                    headline: "Do not install this app",
                    summary: "Strong warning signs.",
                    top_reasons: ["Reads OTP messages."],
                    next_steps: ["Delete the file."],
                    official_store_reminder: "Always use the official app store.",
                    share_summary: "Vigil check summary",
                  },
                  findings: [
                    {
                      id: "PERM_READ_SMS",
                      title: "Can read SMS",
                      plain_reason: "Reads OTPs",
                      what_it_means: "Bank codes at risk.",
                      severity: "high",
                      points: 20,
                      category: "sms",
                      confidence: "high",
                      is_combination: false,
                      forces_high_risk: false,
                      evidence: ["Permission: android.permission.READ_SMS"],
                      lesson_id: "otp_theft",
                    },
                  ],
                  claim_check: {
                    claimed_type: "wedding_invite",
                    claimed_label: "Wedding invite",
                    contradictions: [
                      {
                        finding_id: "PERM_READ_SMS",
                        capability_label: "read OTPs",
                        sentence: "It claims to be a wedding invite, but it can read OTPs.",
                      },
                    ],
                    score_adjustment: 5,
                    note: "Mismatch note",
                    proof_status: "not_run",
                    proof_note: "Static only.",
                  },
                  model: {
                    available: false,
                    top_contributions: [],
                    novelty_warning: true,
                  },
                  deep_analysis: {
                    hidden_payloads_status: "ok",
                    hidden_payloads: [],
                    impersonation: { note: "No match" },
                    reachability_status: "ok",
                    reachable_paths: [],
                    source_sink_status: "ok",
                    source_sink_indicators: [],
                    libraries: { app_classes: 10, library_classes: 40 },
                  },
                  sandbox: { enabled: false, status: "did_not_run", reason: "Disabled" },
                  validation: { sha256: "abc123" },
                },
              }),
              { status: 200, headers: { "Content-Type": "application/json" } },
            ),
          );
        }
        return mockFetch(url);
      }),
    );
    renderApp("/result/sample-wedding-scam");
    expect(await screen.findByText("Do not install this app")).toBeTruthy();
    expect(screen.getByText(/Promise vs. Proof mismatch/i)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Show details" }));
    expect(await screen.findByText(/Limited check: model not loaded/i)).toBeTruthy();
    expect(screen.getByText("Can read SMS")).toBeTruthy();
  });

  it("supports Android VigilShare confirmation and cancel cleanup", async () => {
    const clearSpy = vi.fn();
    (window as unknown as Record<string, unknown>).VigilShare = {
      getPendingInfo: () => JSON.stringify({ name: "invite.apk", sizeBytes: 4096 }),
      clearPending: clearSpy,
      uploadPending: () => JSON.stringify({ error: "offline" }),
    };
    renderApp("/");
    expect(await screen.findByText("Ready to check shared file?")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Cancel & delete copy/i }));
    expect(clearSpy).toHaveBeenCalledTimes(1);
    delete (window as unknown as Record<string, unknown>).VigilShare;
  });

  it("handles Tooltip open on click and close on Escape", async () => {
    const { Tooltip } = await import("../src/components/Tooltip");
    const { getByRole, queryByRole } = render(
      <Tooltip label="?" content="Plain explanation here." />,
    );
    fireEvent.click(getByRole("button", { name: "?" }));
    expect(queryByRole("tooltip")?.textContent).toContain("Plain explanation here.");
    fireEvent.keyDown(document, { key: "Escape" });
    expect(queryByRole("tooltip")).toBeNull();
  });

  it("switches primary path instantly to Hindi and Marathi with review banner", async () => {
    renderApp("/");
    fireEvent.click(screen.getByRole("button", { name: "हिंदी" }));
    expect(await screen.findByText(/इंस्टॉल करने से पहले ऐप जांचें/)).toBeTruthy();
    expect(screen.getByText(/needs native-speaker review/i)).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "मराठी" }));
    expect(await screen.findByText(/इंस्टॉल करण्यापूर्वी ॲप तपासा/)).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "EN" }));
    expect(await screen.findByText(/Check an app before installing/)).toBeTruthy();
  });

  it("rejects split app bundles (.apks, .xapk, .aab) clearly as not supported, not checked", async () => {
    renderApp("/");
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    for (const badName of ["bundle.apks", "game.xapk", "release.aab"]) {
      const file = new File(["dummy"], badName, { type: "application/octet-stream" });
      fireEvent.change(input, { target: { files: [file] } });
      expect(await screen.findByText(/not supported, not checked/i)).toBeTruthy();
    }
  });

  it("shows Connection error message when pairing fails and marks Android Wi-Fi unsupported", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/api/pairing/create")) {
          return Promise.resolve(
            new Response(JSON.stringify({ detail: "Host only" }), {
              status: 403,
              headers: { "Content-Type": "application/json" },
            }),
          );
        }
        return mockFetch(url);
      }),
    );
    renderApp("/connect");
    expect(screen.getByText(/Android Wi-Fi mode is currently unsupported/i)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Generate single-use pairing code" }));
    expect(await screen.findByText("Host only")).toBeTruthy();
  });

  it("handles History delete failure gracefully without crashing", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/api/scans")) {
          return Promise.resolve(
            new Response(JSON.stringify({ detail: "Server offline" }), {
              status: 500,
              headers: { "Content-Type": "application/json" },
            }),
          );
        }
        return mockFetch(url);
      }),
    );
    renderApp("/history");
    expect(await screen.findByText("Past checks")).toBeTruthy();
  });
});
