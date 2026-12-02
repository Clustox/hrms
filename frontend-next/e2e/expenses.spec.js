import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const base = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", company: "Clustox", user_id: "h@x" },
	"hrms.api.has_subordinates": false,
}

test("expenses screen lists claims and submits a new one", async ({ page }) => {
	await mockApi(page, {
		...base,
		"frappe.client.get_list": [{ name: "EXP-1", posting_date: "2026-11-20", total_claimed_amount: 4500, status: "Submitted" }],
		"frappe.client.insert": { name: "EXP-NEW" },
	})
	await page.goto("/expenses")
	await page.waitForSelector('[data-testid="expenses"]')
	await expect(page.locator('[data-testid="expense-item"]')).toHaveCount(1)
	await expect(page.locator('[data-testid="expense-item"]')).toContainText("4,500")

	await page.getByText("New expense").click()
	await page.waitForSelector('[data-testid="exp-submit"]')
	await page.locator('[data-testid="exp-amount"]').fill("1200")
	await page.locator('[data-testid="exp-date"]').fill("2026-12-03")
	await page.locator('[data-testid="exp-submit"]').click()
	await expect(page.locator("body")).toContainText("Expense claim submitted")
})
