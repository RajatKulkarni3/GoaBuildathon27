import { expect, test } from "@playwright/test";

test("shell loads /health and navigates all placeholder pages", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("health-status")).toContainText("apk-risk-analyser (ok)");
  await expect(page.getByRole("heading", { name: "Check an app" })).toBeVisible();

  await page.getByRole("link", { name: "Result" }).click();
  await expect(page.getByRole("heading", { name: "Result" })).toBeVisible();

  await page.getByRole("link", { name: "History" }).click();
  await expect(page.getByRole("heading", { name: "History" })).toBeVisible();

  await page.getByRole("link", { name: "Help and learn" }).click();
  await expect(page.getByRole("heading", { name: "Help and learn" })).toBeVisible();
});
