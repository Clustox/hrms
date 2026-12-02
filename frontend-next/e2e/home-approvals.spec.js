import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const mgrBase = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", user_id: "h@x" },
	"hrms.api.has_subordinates": true,
	"hrms.api.get_leave_balance_map": {},
	"hrms.api.get_holidays_for_employee": [],
	"hrms.api.get_attendance_timesheet": [],
}
const twoPending = [
	{ id: "L1", doctype: "Leave Application", type: "Leave", employee_name: "Ayesha Khan", title: "Annual Leave", detail: "7–9 Dec · 3 days", date: "2026-12-07" },
	{ id: "W1", doctype: "Attendance Request", type: "Work from home", employee_name: "Bilal Ahmed", title: "Work from home", detail: "4 Dec", date: "2026-12-04" },
]

test("manager inline-approves: row leaves and counts + sidebar badge drop (no fake undo on a committed approval)", async ({ page }) => {
	await mockApi(page, {
		...mgrBase,
		"hrms.api.get_pending_approvals": twoPending,
		"hrms.api.bulk_decision": { done: ["L1"], failed: [] },
	})
	await page.goto("/home")
	await page.waitForSelector('[data-testid="approvals-inbox"]')
	await expect(page.locator('[data-testid="approval-row"]')).toHaveCount(2)
	await expect(page.locator('[data-testid="inbox-count"]')).toContainText("2 team requests")
	await expect(page.locator('[data-testid="nav-approvals"]')).toContainText("2")

	await page.locator('[data-testid="approve-btn"]').first().click()

	await expect(page.locator('[data-testid="approval-row"]')).toHaveCount(1)
	await expect(page.locator('[data-testid="inbox-count"]')).toContainText("1 team request")
	await expect(page.locator('[data-testid="nav-approvals"]')).toContainText("1")
	// a confirmation toast, but NO Undo — approve/reject is committed + submitted server-side
	await expect(page.locator('[data-testid="toast-undo"]')).toHaveCount(0)
	// and it must stay gone (no false restore)
	await page.waitForTimeout(300)
	await expect(page.locator('[data-testid="approval-row"]')).toHaveCount(1)
})

test("a non-manager sees no inbox card", async ({ page }) => {
	await mockApi(page, { ...mgrBase, "hrms.api.has_subordinates": false, "hrms.api.get_pending_approvals": [] })
	await page.goto("/home")
	await page.waitForSelector('[data-testid="home"]')
	await expect(page.locator('[data-testid="approvals-inbox"]')).toHaveCount(0)
})
