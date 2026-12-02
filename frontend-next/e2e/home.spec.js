import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

function today() {
	// LOCAL calendar day — must match the app's local date (not UTC), or the "today" row
	// won't line up with the shift card near the UTC midnight boundary.
	const d = new Date()
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
}

const base = {
	"hrms.api.get_current_employee_info": {
		name: "CT-1",
		first_name: "Hamad",
		employee_name: "Hamad Rana",
		designation: "Principal Engineer",
		reports_to: "CT-0",
		user_id: "hamad@x.com",
	},
	"hrms.api.has_subordinates": true,
	"hrms.api.get_leave_balance_map": {
		"Annual Leave": { allocated_leaves: 10, balance_leaves: 1 },
		"Sick Leave": { allocated_leaves: 7, balance_leaves: 2 },
		"Casual Leave": { allocated_leaves: 5, balance_leaves: 5 },
	},
	"hrms.api.get_holidays_for_employee": [{ holiday_date: "2026-12-25", description: "Quaid-e-Azam Day" }],
	"hrms.api.get_pending_approvals": [
		{ id: "L1", doctype: "Leave Application", type: "Leave", employee_name: "Ayesha Khan", title: "Annual Leave", detail: "7–9 Dec · 3 days", date: "2026-12-07" },
	],
}

function withTimesheet() {
	return {
		...base,
		"hrms.api.get_attendance_timesheet": [
			{ attendance_date: today(), in_time: today() + " 09:05:00", out_time: null, working_hours: 0, status: "Checked In" },
		],
	}
}

test.describe("Home dashboard", () => {
	test("renders greeting, leave balance, and a working keyboard shortcut", async ({ page }) => {
		await mockApi(page, withTimesheet())
		await page.goto("/home")
		await page.waitForSelector('[data-testid="home"]')

		// greeting
		await expect(page.locator('[data-testid="greeting"]')).toContainText("Hamad")
		// annual leave stat card: "1 of 10 days left"
		await expect(page.locator('[data-testid="home"]')).toContainText(/of 10 days left/)
		// copy rule: never the internal product name
		await expect(page.locator("body")).not.toContainText("Frappe HR")

		// keyboard shortcut L jumps to Leaves
		await page.keyboard.press("l")
		await expect(page).toHaveURL(/\/leaves/)
	})

	test("shows the live on-the-clock chip when checked in", async ({ page }) => {
		await mockApi(page, withTimesheet())
		await page.goto("/home")
		await page.waitForSelector('[data-testid="home"]')
		await expect(page.locator('[data-testid="status-chip"]')).toContainText("On the clock")
	})
})
