import { expect, test } from "@playwright/test";

test("primary flow, sample result, help page, and expert model page work cleanly", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.getByTestId("health-status")).toContainText("Connected");
  await expect(page.getByRole("heading", { name: "Check an app before installing" })).toBeVisible();
  await page.screenshot({ path: "test-results/check-laptop.png", fullPage: true });

  // Open labelled High risk Sample report
  await page.getByText("Wedding invitation (High risk example)").click();
  await expect(page.getByTestId("verdict-card")).toContainText("Do not install this app");
  await expect(page.getByText("Sample report — built from synthetic features")).toBeVisible();
  await page.screenshot({ path: "test-results/result-laptop.png", fullPage: true });

  // Toggle Expert view and verify charts appear
  await page.getByRole("checkbox", { name: "Expert view" }).check();
  const primaryNav = page.getByRole("navigation", { name: "Primary" });
  await expect(primaryNav.getByRole("link", { name: "Model" })).toBeVisible();
  await primaryNav.getByRole("link", { name: "Model" }).click();
  await expect(page.getByRole("heading", { name: "Model evaluation (Expert view)" })).toBeVisible();

  // Help page has India 1930 helpline
  await primaryNav.getByRole("link", { name: "Help" }).click();
  await expect(page.getByText("National Cyber Crime Helpline (1930)")).toBeVisible();

  // Mobile phone width layout check
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Check an app before installing" })).toBeVisible();
  await page.screenshot({ path: "test-results/check-phone.png", fullPage: true });
});
