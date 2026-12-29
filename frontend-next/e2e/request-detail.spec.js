import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const leaveFields = [
	{ fieldname: "leave_type", fieldtype: "Data", label: "Leave type" },
	{ fieldname: "from_date", fieldtype: "Date", label: "From" },
]

const url = (name) => `/requests/${encodeURIComponent("Leave Application")}/${name}`

test("owner opens their pending leave: sees details + Withdraw, no Approve", async ({ page }) => {
	await mockApi(page, {
		"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Sarah", user_id: "s@x" },
		"hrms.api.has_subordinates": false,
		"hrms.api.get_pending_approvals": [],
		"hrms.api.get_doctype_fields": leaveFields,
		"frappe.client.get": { doctype: "Leave Application", name: "LV1", employee: "CT-1", docstatus: 0, status: "Open", leave_type: "Annual Leave" },
		"frappe.client.get_doc_permissions": { has_permission: { read: 1, write: 1, submit: 0, cancel: 0 } },
	})
	await page.goto(url("LV1"))
	await page.waitForSelector('[data-testid="doc-detail"]')

	await expect(page.locator('[data-testid="doc-detail"]')).toContainText("Open")
	await expect(page.locator('[data-testid="docdetail-withdraw"]')).toBeVisible()
	await expect(page.locator('[data-testid="docdetail-approve"]')).toHaveCount(0)
})

test("manager opens a report's pending leave: Approve submits it", async ({ page }) => {
	await mockApi(page, {
		"hrms.api.get_current_employee_info": { name: "CT-MGR", employee_name: "David", user_id: "d@x" },
		"hrms.api.has_subordinates": true,
		"hrms.api.get_pending_approvals": [],
		"hrms.api.get_doctype_fields": leaveFields,
		"frappe.client.get": { doctype: "Leave Application", name: "LV2", employee: "CT-1", docstatus: 0, status: "Open", leave_type: "Annual Leave" },
		"frappe.client.get_doc_permissions": { has_permission: { read: 1, write: 1, submit: 1, cancel: 0 } },
		"frappe.client.set_value": {},
		"frappe.client.submit": {},
	})
	await page.goto(url("LV2"))
	await page.waitForSelector('[data-testid="doc-detail"]')

	await expect(page.locator('[data-testid="docdetail-approve"]')).toBeVisible()
	const submitReq = page.waitForRequest((r) => r.url().includes("/api/method/frappe.client.submit"))
	await page.locator('[data-testid="docdetail-approve"]').click()
	await submitReq
})
