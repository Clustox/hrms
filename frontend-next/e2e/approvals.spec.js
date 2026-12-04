import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const base = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", user_id: "h@x" },
	"hrms.api.has_subordinates": true,
	"hrms.api.get_leave_balance_map": {},
	"hrms.api.get_holidays_for_employee": [],
	"hrms.api.get_attendance_timesheet": [],
}
const two = [
	{ id: "L1", doctype: "Leave Application", type: "Leave", employee_name: "Ayesha Khan", detail: "7–9 Dec", date: "2026-12-07" },
	{ id: "W1", doctype: "Attendance Request", type: "Work from home", employee_name: "Bilal Ahmed", detail: "4 Dec", date: "2026-12-04" },
]

test("bulk approve resolves all selected and empties the list", async ({ page }) => {
	await mockApi(page, { ...base, "hrms.api.get_pending_approvals": two, "hrms.api.bulk_decision": { done: ["L1", "W1"], failed: [] } })
	await page.goto("/approvals")
	await page.waitForSelector('[data-testid="approvals"]')
	await expect(page.locator('[data-testid="approval-row"]')).toHaveCount(2)

	await page.locator('[data-testid="select-all"]').click()
	await page.locator('[data-testid="bulk-approve"]').click()

	await expect(page.locator('[data-testid="approval-row"]')).toHaveCount(0)
})

test("a manager can open a request row to see its details", async ({ page }) => {
	await mockApi(page, {
		...base,
		"hrms.api.get_pending_approvals": two,
		"hrms.api.get_doctype_fields": [{ fieldname: "leave_type", fieldtype: "Data", label: "Leave type" }],
		"frappe.client.get": { doctype: "Leave Application", name: "L1", employee: "CT-9", docstatus: 0, status: "Open", leave_type: "Annual Leave" },
		"frappe.client.get_doc_permissions": { permissions: { read: 1, write: 1, submit: 1, cancel: 0 } },
	})
	await page.goto("/approvals")
	await page.waitForSelector('[data-testid="approvals"]')
	await page.locator('[data-testid="approval-open"]').first().click()
	await page.waitForSelector('[data-testid="doc-detail"]')
	await expect(page).toHaveURL(/\/requests\/Leave%20Application\/L1/)
	await expect(page.locator('[data-testid="docdetail-approve"]')).toBeVisible()
})

test("partial failure keeps the failed row and reports the result", async ({ page }) => {
	await mockApi(page, {
		...base,
		"hrms.api.get_pending_approvals": two,
		"hrms.api.bulk_decision": { done: ["L1"], failed: [{ name: "W1", error: "not an approver" }] },
	})
	await page.goto("/approvals")
	await page.waitForSelector('[data-testid="approvals"]')

	await page.locator('[data-testid="select-all"]').click()
	await page.locator('[data-testid="bulk-approve"]').click()

	await expect(page.locator('[data-testid="approval-row"]')).toHaveCount(1)
	await expect(page.locator("body")).toContainText("couldn't be processed")
})

test("switching the type filter clears any selection (no acting on hidden rows)", async ({ page }) => {
	await mockApi(page, { ...base, "hrms.api.get_pending_approvals": two })
	await page.goto("/approvals")
	await page.waitForSelector('[data-testid="approvals"]')

	await page.locator('[data-testid="select-all"]').click()
	await expect(page.locator('[data-testid="bulk-bar"]')).toBeVisible()

	await page.getByRole("button", { name: "Leave", exact: true }).click()
	await expect(page.locator('[data-testid="bulk-bar"]')).toHaveCount(0)
})
