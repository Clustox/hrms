import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

test("profile shows education and work history from the Employee doc", async ({ page }) => {
	await mockApi(page, {
		"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Sarah Phillips", user_id: "s@x", designation: "Engineer" },
		"hrms.api.has_subordinates": false,
		"frappe.client.get": {
			doctype: "Employee",
			name: "CT-1",
			date_of_birth: "1992-04-05",
			blood_group: "O+",
			education: [{ school_univ: "FAST", qualification: "BS Software Engineering", year_of_passing: 2014 }],
			external_work_history: [{ company_name: "Acme Corp", designation: "Senior Dev", total_experience: "3 years" }],
		},
	})
	await page.goto("/profile")
	await page.waitForSelector('[data-testid="profile-sections"]')

	await expect(page.locator('[data-testid="profile-sections"]')).toContainText("BS Software Engineering")
	await expect(page.locator('[data-testid="profile-sections"]')).toContainText("FAST")
	await expect(page.locator('[data-testid="profile-sections"]')).toContainText("Senior Dev")
	await expect(page.locator('[data-testid="profile-sections"]')).toContainText("Acme Corp")
})
