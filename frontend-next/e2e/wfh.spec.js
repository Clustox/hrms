import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const base = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", user_id: "h@x" },
	"hrms.api.has_subordinates": false,
}

test("wfh screen lists requests and submits a new one", async ({ page }) => {
	await mockApi(page, {
		...base,
		"frappe.client.get_list": [{ name: "W1", from_date: "2026-12-04", to_date: "2026-12-04", status: "Pending", explanation: "Home" }],
		"frappe.client.insert": { name: "W-NEW" },
	})
	await page.goto("/wfh")
	await page.waitForSelector('[data-testid="wfh"]')
	await expect(page.locator('[data-testid="wfh-item"]')).toHaveCount(1)

	await page.getByText("Request WFH").click()
	await page.waitForSelector('[data-testid="req-submit"]')
	await expect(page.locator('[data-testid="req-reason"]')).toHaveValue("Work From Home")
	await page.locator('[data-testid="req-date"]').fill("2026-12-10")
	await page.locator('[data-testid="req-submit"]').click()
	await expect(page.locator("body")).toContainText("Request submitted")
})
