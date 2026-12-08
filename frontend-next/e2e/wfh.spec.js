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
		"hrms.hr.doctype.attendance_request.attendance_request.get_my_approvers": {
			team_lead: "tl@x", team_lead_name: "Tariq Lead", manager: "mg@x", manager_name: "Mona Manager",
		},
		"frappe.client.insert": { name: "W-NEW" },
	})
	await page.goto("/wfh")
	await page.waitForSelector('[data-testid="wfh"]')
	await expect(page.locator('[data-testid="wfh-item"]')).toHaveCount(1)
	// status filter tabs are present
	await expect(page.locator('[data-testid="filter-tabs"]')).toBeVisible()

	await page.getByText("Request WFH").click()
	await page.waitForSelector('[data-testid="req-submit"]')
	await expect(page.locator('[data-testid="req-reason"]')).toHaveValue("Work From Home")
	// the employee sees who will approve
	await expect(page.locator("body")).toContainText("Tariq Lead")
	await expect(page.locator("body")).toContainText("Mona Manager")
	await page.locator('[data-testid="req-from"]').fill("2026-12-10")
	await page.locator('[data-testid="req-explanation"]').fill("Working from home")
	await page.locator('[data-testid="req-submit"]').click()
	await expect(page.locator("body")).toContainText("Request submitted")
})
