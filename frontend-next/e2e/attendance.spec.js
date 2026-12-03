import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const _d = new Date()
const today = `${_d.getFullYear()}-${String(_d.getMonth() + 1).padStart(2, "0")}-${String(_d.getDate()).padStart(2, "0")}`

export const base = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", user_id: "h@x" },
	"hrms.api.has_subordinates": false,
	"hrms.api.get_holidays_for_employee": [],
	"hrms.api.get_attendance_timesheet": [
		{ attendance_date: today, in_time: today + " 09:00:00", out_time: today + " 18:00:00", working_hours: 9, status: "Present" },
	],
	"frappe.client.get_list": [],
}

test("attendance screen shows KPI strip + calendar and switches month", async ({ page }) => {
	await mockApi(page, base)
	await page.goto("/attendance")
	await page.waitForSelector('[data-testid="attendance"]')

	await expect(page.locator('[data-testid="kpi-strip"]')).toContainText("Present")
	await expect(page.locator('[data-testid="day"]').first()).toBeVisible()

	const label = await page.locator('[data-testid="month-label"]').textContent()
	await page.locator('[data-testid="next-month"]').click()
	await expect(page.locator('[data-testid="month-label"]')).not.toHaveText(label)

	await expect(page.locator("body")).not.toContainText("Frappe HR")
})

test("selecting a day shows its timeline; an empty day offers to request attendance", async ({ page }) => {
	await mockApi(page, base)
	await page.goto("/attendance")
	await page.waitForSelector('[data-testid="attendance"]')

	// today has a record -> timeline with check-in
	await page.locator(`[data-date="${today}"]`).click()
	await expect(page.locator('[data-testid="selected-day"]')).toContainText("Check-in")

	// a day with no record -> request button
	const first = today.slice(0, 8) + "01"
	const emptyDay = first === today ? today.slice(0, 8) + "02" : first
	await page.locator(`[data-date="${emptyDay}"]`).click()
	await expect(page.locator('[data-testid="request-day-btn"]')).toBeVisible()
})

test("timesheet table shows worked hours and exports a CSV", async ({ page }) => {
	await mockApi(page, base)
	await page.goto("/attendance")
	await page.waitForSelector('[data-testid="timesheet"]')
	await expect(page.locator('[data-testid="ts-row"]').first()).toContainText("9h 00m")

	const [download] = await Promise.all([page.waitForEvent("download"), page.locator('[data-testid="export-csv"]').click()])
	expect(download.suggestedFilename()).toMatch(/attendance-\d{4}-\d{2}\.csv/)
})

test("recent requests show status pills and a Finish link for drafts", async ({ page }) => {
	await mockApi(page, {
		...base,
		"frappe.client.get_list": [
			{ name: "AR1", status: "Pending", docstatus: 0, reason: "Work From Home", from_date: "2026-12-04" },
			{ name: "AR2", status: "Draft", docstatus: 0, reason: "Missed Punch", from_date: "2026-12-05" },
		],
	})
	await page.goto("/attendance")
	await page.waitForSelector('[data-testid="recent-requests"]')
	await expect(page.locator('[data-testid="recent-requests"]')).toContainText("Pending")
	await expect(page.locator('[data-testid="finish-link"]')).toBeVisible()
	await expect(page.locator('[data-testid="request-item"]')).toHaveCount(2)
})

test("requesting a specific day opens the WFH/On-Duty form and submits", async ({ page }) => {
	await mockApi(page, { ...base, "frappe.client.insert": { name: "AR-NEW" } })
	await page.goto("/attendance")
	await page.waitForSelector('[data-testid="attendance"]')

	// an empty day offers "Request this day" -> the WFH/On-Duty attendance request form
	const first = today.slice(0, 8) + "01"
	const emptyDay = first === today ? today.slice(0, 8) + "02" : first
	await page.locator(`[data-date="${emptyDay}"]`).click()
	await page.locator('[data-testid="request-day-btn"]').click()
	await page.waitForSelector('[data-testid="req-submit"]')
	await page.locator('[data-testid="req-explanation"]').fill("On client site")
	await page.locator('[data-testid="req-submit"]').click()

	await expect(page.locator("body")).toContainText("Request submitted")
	await expect(page.locator('[data-testid="req-submit"]')).toHaveCount(0)
})

test("team view lists reports and drills into a member's timesheet", async ({ page }) => {
	await mockApi(page, {
		...base,
		"hrms.api.has_subordinates": true,
		// real API: requires from_date/to_date and returns a { rows: [...] } envelope
		"hrms.api.get_timesheet_overview": (p) => ({ rows: p.from_date ? [{ employee: "CT-2", employee_name: "Rep One", present: 18 }] : [] }),
		"hrms.api.get_team_member_attendance_timesheet": [
			{ attendance_date: today, in_time: today + " 09:00:00", out_time: today + " 18:00:00", working_hours: 9, status: "Present" },
		],
	})
	await page.goto("/attendance")
	await page.waitForSelector('[data-testid="attendance"]')
	await page.getByRole("button", { name: "Team", exact: true }).click()
	await expect(page.locator('[data-testid="team-row"]')).toHaveCount(1)
	await expect(page.locator('[data-testid="team-row"]')).toContainText("Rep One")
	await page.locator('[data-testid="team-row"]').first().click()
	await expect(page.locator('[data-testid="timesheet"]')).toBeVisible()
})

test("non-manager cannot open the Team view", async ({ page }) => {
	await mockApi(page, { ...base, "hrms.api.has_subordinates": false })
	await page.goto("/attendance")
	await page.waitForSelector('[data-testid="attendance"]')
	await expect(page.getByRole("button", { name: "Team", exact: true })).toBeDisabled()
})
