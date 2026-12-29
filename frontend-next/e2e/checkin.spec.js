import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

// Check-in captures GPS (HR Settings may require it); grant it for the suite.
test.use({ geolocation: { latitude: 31.5308671, longitude: 74.3241873 }, permissions: ["geolocation"] })

const emp = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", user_id: "h@x" },
	"hrms.api.has_subordinates": false,
	"hrms.api.get_leave_balance_map": {},
	"hrms.api.get_holidays_for_employee": [],
	"hrms.api.get_pending_approvals": [],
}

test("checking in flips the card to on-the-clock and offers Undo", async ({ page }) => {
	await mockApi(page, {
		...emp,
		"hrms.api.get_attendance_timesheet": [], // no row today -> checked out
		"frappe.client.insert": { name: "EMP-CKIN-NEW" },
	})
	await page.goto("/home")
	await page.waitForSelector('[data-testid="home"]')
	await expect(page.locator('[data-testid="checkin-btn"]')).toContainText("Check in")

	await page.click('[data-testid="checkin-btn"]')

	await expect(page.locator('[data-testid="status-chip"]')).toContainText("On the clock")
	await expect(page.locator('[data-testid="toast-undo"]')).toBeVisible()
	await expect(page.locator('[data-testid="checkin-btn"]')).toContainText("Check out")
	// #2 regression: the shift card must actually reflect the running shift, not stay idle
	await expect(page.locator('[data-testid="home"]')).toContainText("Checked in today")
})

test("a stale >24h IN still shows Check in, not Check out", async ({ page }) => {
	const yesterday = new Date(Date.now() - 26 * 3600 * 1000).toISOString().slice(0, 10)
	await mockApi(page, {
		...emp,
		"hrms.api.get_attendance_timesheet": [
			{ attendance_date: yesterday, in_time: yesterday + " 09:00:00", out_time: null, working_hours: 0, status: "Missing Punch" },
		],
	})
	await page.goto("/home")
	await page.waitForSelector('[data-testid="home"]')
	await expect(page.locator('[data-testid="checkin-btn"]')).toContainText("Check in")
})
