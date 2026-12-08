import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const _d = new Date()
const today = `${_d.getFullYear()}-${String(_d.getMonth() + 1).padStart(2, "0")}-${String(_d.getDate()).padStart(2, "0")}`

const base = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", user_id: "h@x" },
	"hrms.api.has_subordinates": false,
	"hrms.api.get_holidays_for_employee": [],
	"hrms.api.get_attendance_timesheet": [{ attendance_date: today, in_time: today + " 09:00:00", out_time: null, working_hours: 0, status: "Present" }],
	"frappe.client.get_list": [],
}

test("Fix a punch is an IN/OUT + time punch request", async ({ page }) => {
	await mockApi(page, { ...base, "frappe.client.insert": { name: "AR-NEW" } })
	await page.goto("/attendance")
	await page.waitForSelector('[data-testid="attendance"]')

	await page.getByRole("button", { name: "Fix a punch" }).click()
	await page.waitForSelector('[data-testid="punch-log-type"]')

	// the punch form asks which punch + a time (not just a WFH reason)
	await expect(page.locator('[data-testid="punch-log-type"]')).toContainText("Check-in")
	await expect(page.locator('[data-testid="punch-log-type"]')).toContainText("Check-out")
	await expect(page.locator('[data-testid="punch-time"]')).toBeVisible()

	await page.locator('[data-testid="punch-date"]').fill(today)
	await page.locator('[data-testid="punch-log-type"]').selectOption("OUT")
	await page.locator('[data-testid="punch-time"]').fill("23:00:00")
	await page.locator('[data-testid="punch-reason"]').fill("Forgot to check out")

	const insertReq = page.waitForRequest((r) => r.url().includes("/api/method/frappe.client.insert"))
	await page.locator('[data-testid="punch-submit"]').click()
	const req = await insertReq
	const doc = req.postDataJSON().doc
	expect(doc.custom_log_type).toBe("OUT")
	expect(doc.custom_is_punch_request).toBe(1)
	await expect(page.locator("body")).toContainText("Punch request submitted")
})
