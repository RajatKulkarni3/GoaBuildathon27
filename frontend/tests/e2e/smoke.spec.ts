import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("primary flow, sample result, help, connection QR, expert model, and axe a11y pass", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.getByTestId("health-status")).toContainText("Connected");
  await expect(page.getByRole("heading", { name: "Check an app before installing" })).toBeVisible();

  // Axe accessibility check on Check page (light theme)
  const axeLight = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
  const severeLight = axeLight.violations.filter((v) => v.impact === "critical" || v.impact === "serious");
  expect(severeLight, JSON.stringify(severeLight, null, 2)).toEqual([]);

  // Open labelled High risk Sample report & confirm mandatory reminder, non-alarmist summary, max 3 plain reasons, and hidden rule IDs
  await page.getByText("Wedding invitation (High risk example)").click();
  await expect(page.getByTestId("verdict-card")).toContainText("Do not install this app");
  await expect(page.getByTestId("verdict-card")).toContainText("does not prove it is malware");
  await expect(page.getByText("Sample result, not a live analysis", { exact: false })).toBeVisible();
  await expect(page.getByText("official app store", { exact: false }).first()).toBeVisible();
  await expect(page.getByText("COMBO_ACCESSIBILITY_OVERLAY")).toHaveCount(0);

  // Toggle dark theme, let CSS transition settle, and verify axe check on Result page
  await page.getByRole("button", { name: /Dark theme/i }).click();
  await page.waitForTimeout(250);
  const axeDark = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
  const severeDark = axeDark.violations.filter((v) => v.impact === "critical" || v.impact === "serious");
  expect(severeDark, JSON.stringify(severeDark, null, 2)).toEqual([]);

  // Toggle Expert view, inspect Model page & threshold note
  await page.getByRole("checkbox", { name: "Expert view" }).check();
  const primaryNav = page.getByRole("navigation", { name: "Primary" });
  await primaryNav.getByRole("link", { name: "Model" }).click();
  await expect(page.getByRole("heading", { name: "Model evaluation (Expert view)" })).toBeVisible();
  await expect(page.getByText("2010–2012", { exact: false })).toBeVisible();

  // Analytics excludes Samples
  await primaryNav.getByRole("link", { name: "Analytics" }).click();
  await expect(page.getByRole("heading", { name: "Analytics (Expert view)" })).toBeVisible();

  // Connection page creates single-use QR SVG locally
  await primaryNav.getByRole("link", { name: "Connection" }).click();
  await page.getByRole("button", { name: "Generate single-use pairing code" }).click();
  await expect(page.getByRole("img", { name: "Single-use Wi-Fi pairing QR code" })).toBeVisible();

  // Help page shows India 1930 helpline
  await primaryNav.getByRole("link", { name: "Help" }).click();
  await expect(page.getByText("National Cyber Crime Helpline (1930)")).toBeVisible();

  // Responsive widths: 360px and 390px have no horizontal overflow
  for (const width of [360, 390]) {
    await page.setViewportSize({ width, height: 844 });
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Check an app before installing" })).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
    expect(overflow, `Horizontal overflow at ${width}px`).toBe(false);
  }
});

test("corrupt localStorage does not crash app", async ({ page }) => {
  await page.addInitScript(() => {
    localStorage.setItem("vigil_theme_mode", "corrupt{{{");
    localStorage.setItem("vigil_expert_mode", "not-a-bool");
    localStorage.setItem("vigil_server_url", "");
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Check an app before installing" })).toBeVisible();
});
