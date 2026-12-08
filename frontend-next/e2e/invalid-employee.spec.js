import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

test("a signed-in user with no Employee record is routed to the invalid-employee screen", async ({ page }) => {
	await mockApi(page, {
		"hrms.api.get_current_employee_info": null, // clean success, but no employee
		"hrms.api.has_subordinates": false,
		"hrms.api.get_leave_balance_map": {},
		"hrms.api.get_attendance_timesheet": [],
		"hrms.api.get_holidays_for_employee": [],
		"hrms.api.get_pending_approvals": [],
	})
	await page.goto("/home")
	await expect(page).toHaveURL(/\/invalid-employee/)
	await expect(page.locator("body")).toContainText("No employee record found")
})
