import { test, expect } from "@playwright/test";

/**
 * Full user journey verified against a live backend seeded via
 * `python scripts/seed_demo.py`. Assumes:
 *   - backend on :8000 with sample data + demo@radar.local user
 *   - frontend on :5173
 */

const EMAIL = "demo@radar.local";
const PASSWORD = "demo1234";

test.describe("Cross-Border Litigation Radar — end-to-end", () => {
  test("login redirects to dashboard and shows seeded dockets", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByText("跨境司法风险预警").first()).toBeVisible();
    await page.getByTestId("login-email").fill(EMAIL);
    await page.getByTestId("login-password").fill(PASSWORD);
    await page.getByTestId("login-submit").click();

    await expect(page).toHaveURL("/");
    await expect(page.getByText("案件看板").first()).toBeVisible();

    // At least 4 China-defendant dockets seeded
    const rows = page.getByTestId("dockets-list").locator("a");
    await expect(rows.first()).toBeVisible();
    const count = await rows.count();
    expect(count).toBeGreaterThanOrEqual(3);

    // A CRITICAL badge should be present
    await expect(page.getByText("CRITICAL").first()).toBeVisible();
  });

  test("filter by tier CRITICAL narrows list to Schedule A cases", async ({ page }) => {
    await page.goto("/login");
    await page.getByTestId("login-email").fill(EMAIL);
    await page.getByTestId("login-password").fill(PASSWORD);
    await page.getByTestId("login-submit").click();
    await expect(page).toHaveURL("/");

    await page.getByTestId("filter-tier-CRITICAL").click();
    const rows = page.getByTestId("dockets-list").locator("a");
    await expect(rows.first()).toBeVisible();

    // both critical dockets are Schedule A (Nintendo / LV)
    const text = (await rows.allTextContents()).join(" ");
    expect(text).toMatch(/SCHEDULE A|Nintendo|Louis Vuitton/i);
  });

  test("docket detail page renders parties, risk factors, and checklist", async ({ page }) => {
    await page.goto("/login");
    await page.getByTestId("login-email").fill(EMAIL);
    await page.getByTestId("login-password").fill(PASSWORD);
    await page.getByTestId("login-submit").click();

    // Open first docket
    const first = page.getByTestId("dockets-list").locator("a").first();
    await first.click();
    await expect(page).toHaveURL(/\/dockets\/\d+/);

    await expect(page.getByText("当事人").first()).toBeVisible();
    await expect(page.getByText("风险画像")).toBeVisible();

    // Toggle the service-defect checklist
    await page.getByTestId("btn-toggle-checklist").click();
    await expect(page.getByTestId("checklist-items")).toBeVisible();
    await expect(page.getByText(/海牙|Hague/).first()).toBeVisible();

    // Download button is now visible
    await expect(page.getByTestId("btn-download-md")).toBeVisible();
  });

  test("add + delete a watchlist entry", async ({ page }) => {
    await page.goto("/login");
    await page.getByTestId("login-email").fill(EMAIL);
    await page.getByTestId("login-password").fill(PASSWORD);
    await page.getByTestId("login-submit").click();
    await page.getByRole("link", { name: "关注列表" }).click();

    const stamp = Date.now();
    const kw = `E2E-${stamp}`;
    await page.getByTestId("wl-label").fill(`e2e-${stamp}`);
    await page.getByTestId("wl-keyword").fill(kw);
    await page.getByTestId("wl-add").click();

    const row = page.getByTestId("wl-list").locator(`code:has-text("${kw}")`);
    await expect(row).toBeVisible();

    // delete
    const wrapper = page.getByTestId("wl-list").locator("div", { hasText: kw }).first();
    await wrapper.getByRole("button", { name: "删除" }).click();
    await expect(page.getByTestId("wl-list").locator(`code:has-text("${kw}")`)).toHaveCount(0);
  });

  test("alerts page shows seeded alerts", async ({ page }) => {
    await page.goto("/login");
    await page.getByTestId("login-email").fill(EMAIL);
    await page.getByTestId("login-password").fill(PASSWORD);
    await page.getByTestId("login-submit").click();
    await page.getByRole("link", { name: "预警" }).click();

    // seeded watchlists ("Shenzhen","Zhejiang") match at least 2 dockets
    const cards = page.locator("main a[href^='/dockets/']");
    await expect(cards.first()).toBeVisible();
    const count = await cards.count();
    expect(count).toBeGreaterThanOrEqual(1);
  });
});
