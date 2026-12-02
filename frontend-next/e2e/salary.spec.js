import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

test("salary screen lists payslips with net pay and a download link", async ({ page }) => {
	await mockApi(page, {
		"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", user_id: "h@x" },
		"hrms.api.has_subordinates": false,
		"frappe.client.get_list": [
			{ name: "SAL-001", start_date: "2026-11-01", end_date: "2026-11-30", net_pay: 250000, docstatus: 1 },
		],
	})
	await page.goto("/salary")
	await page.waitForSelector('[data-testid="salary"]')
	await expect(page.locator('[data-testid="slip-item"]')).toHaveCount(1)
	await expect(page.locator('[data-testid="slip-item"]')).toContainText("250,000")
	await expect(page.locator('[data-testid="slip-download"]')).toHaveAttribute("href", /download_pdf.*SAL-001/)
})
