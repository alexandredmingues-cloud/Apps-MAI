import { expect, test } from "@playwright/test";

const PUBLIC_PAGES = ["/site", "/annonces", "/mon-compte"];

for (const [label, viewport] of [
  ["desktop", { width: 1440, height: 900 }],
  ["mobile", { width: 390, height: 844 }],
] as const) {
  test.describe(`Responsive ${label}`, () => {
    test.use({ viewport });

    for (const path of PUBLIC_PAGES) {
      test(`${path} ne déborde pas horizontalement`, async ({ page }) => {
        const response = await page.goto(path, { waitUntil: "networkidle" });
        expect(response?.status()).toBe(200);
        await expect(page.locator("header")).toBeVisible();
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - document.documentElement.clientWidth
        );
        expect(overflow).toBeLessThanOrEqual(2);
      });
    }
  });
}
