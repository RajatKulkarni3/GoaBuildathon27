import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "../src/App";

function renderApp(initialPath = "/") {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialPath]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("App shell (Stage A)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("displays the /health response and navigation links", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      json: async () => ({ status: "ok", service: "apk-risk-analyser", stage: "A" }),
    } as Response);

    renderApp("/");

    expect(screen.getByRole("link", { name: "Check" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Result" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "History" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Help and learn" })).toBeTruthy();

    await waitFor(() => {
      expect(screen.getByTestId("health-status").textContent).toContain("apk-risk-analyser (ok)");
    });
  });

  it("renders placeholder pages", () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      json: async () => ({ status: "ok", service: "apk-risk-analyser", stage: "A" }),
    } as Response);

    renderApp("/help");
    expect(screen.getByRole("heading", { name: "Help and learn" })).toBeTruthy();
    expect(screen.getByText(/Not implemented yet/i)).toBeTruthy();
  });
});
