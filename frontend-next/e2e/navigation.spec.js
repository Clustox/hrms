import { test, expect } from "@playwright/test"

test.describe("navigation + overlay lifecycle", () => {
	test("opening an overlay then navigating dismisses it (no bleed-through)", async ({ page }) => {
		await page.goto("/home")
		await page.waitForSelector('[data-testid="view-home"]')

		// Force an overlay open via the dev store hook.
		await page.evaluate(() => window.__app.ui.open("demo"))
		expect(await page.evaluate(() => window.__app.ui.openOverlays.length)).toBe(1)

		await page.click('[data-testid="nav-approvals"]')
		await expect(page).toHaveURL(/\/approvals/)
		await page.waitForSelector('[data-testid="view-approvals"]')

		// router.afterEach must have closed it.
		expect(await page.evaluate(() => window.__app.ui.openOverlays.length)).toBe(0)
	})

	test("views remount on revisit (fresh data, not a stale cached page)", async ({ page }) => {
		await page.goto("/home")
		await page.waitForSelector('[data-testid="view-home"]')
		const first = await page.evaluate(() => (window.__mounts && window.__mounts.home) || 0)

		await page.click('[data-testid="nav-approvals"]')
		await page.waitForSelector('[data-testid="view-approvals"]')
		await page.click('[data-testid="nav-home"]')
		await page.waitForSelector('[data-testid="view-home"]')

		const second = await page.evaluate(() => (window.__mounts && window.__mounts.home) || 0)
		expect(second).toBe(first + 1)
	})

	test("breadcrumb shows a human page name, never the internal product name", async ({ page }) => {
		await page.goto("/home")
		const crumb = await page.textContent('[data-testid="breadcrumb"]')
		expect(crumb).toContain("Clustox People")
		expect(crumb).not.toContain("Frappe HR")
	})
})
