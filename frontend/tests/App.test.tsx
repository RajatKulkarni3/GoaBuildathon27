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
});
