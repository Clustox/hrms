import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const base = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", user_id: "h@x" },
	"hrms.api.has_subordinates": false,
	"hrms.api.get_leave_balance_map": {
		"Annual Leave": { allocated_leaves: 10, balance_leaves: 6 },
		"Sick Leave": { allocated_leaves: 7, balance_leaves: 7 },
	},
	"hrms.api.get_leave_applications": [
		{ name: "LV1", leave_type: "Annual Leave", from_date: "2026-11-10", to_date: "2026-11-12", total_leave_days: 3, status: "Approved" },
	],
	"hrms.api.get_holidays_for_employee": [],
	"hrms.api.get_leave_approval_details": { leave_approver: "mgr@x.com", leave_approver_name: "Manager", department_approvers: [] },
}

test("leave screen shows balances + recent leaves and submits a request", async ({ page }) => {
	await mockApi(page, { ...base, "frappe.client.insert": { name: "LV-NEW" } })
	await page.goto("/leaves")
	await page.waitForSelector('[data-testid="leaves"]')

	await expect(page.locator('[data-testid="balance-cards"]')).toContainText("Annual Leave")
	await expect(page.locator('[data-testid="leave-item"]').first()).toBeVisible()

	await page.getByText("Request leave").click()
	await page.waitForSelector('[data-testid="leave-submit"]')
	await page.locator('[data-testid="leave-from"]').fill("2026-12-07") // Mon
	await page.locator('[data-testid="leave-to"]').fill("2026-12-11") // Fri -> 5 working days
	await expect(page.locator('[data-testid="leave-summary"]')).toContainText("5")

	await page.locator('[data-testid="leave-submit"]').click()
	await expect(page.locator("body")).toContainText("Leave request submitted")
})

test("a type the employee isn't eligible for yet shows locked and can't be requested", async ({ page }) => {
	await mockApi(page, {
		...base,
		"hrms.api.get_leave_balance_map": {
			"Casual Leave": { allocated_leaves: 7, balance_leaves: 7, eligible: true, eligible_from: null },
			"Hajj Leave": { allocated_leaves: 10, balance_leaves: 10, eligible: false, eligible_from: "2027-08-07" },
		},
	})
	await page.goto("/leaves")
	await page.waitForSelector('[data-testid="leaves"]')

	// The locked type still shows a card, but greyed with an "Eligible from" note
	const locked = page.locator('[data-testid="balance-card-locked"]')
	await expect(locked).toContainText("Hajj Leave")
	await expect(locked).toContainText("Eligible from")

	// ...and it is not offered in the apply dropdown
	await page.getByText("Request leave").click()
	await page.waitForSelector('[data-testid="leave-type"]')
	const options = await page.locator('[data-testid="leave-type"] option').allTextContents()
	expect(options.some((o) => o.includes("Casual Leave"))).toBe(true)
	expect(options.some((o) => o.includes("Hajj Leave"))).toBe(false)
})

test("an over-balance request offers leave without pay", async ({ page }) => {
	await mockApi(page, { ...base, "hrms.api.get_leave_balance_map": { "Annual Leave": { allocated_leaves: 10, balance_leaves: 1 } } })
	await page.goto("/leaves")
	await page.waitForSelector('[data-testid="leaves"]')
	await page.getByText("Request leave").click()
	await page.locator('[data-testid="leave-from"]').fill("2026-12-07")
	await page.locator('[data-testid="leave-to"]').fill("2026-12-11")
	await expect(page.locator('[data-testid="over-balance"]')).toBeVisible()
	// over-balance cannot be submitted (no fake LWOP)
	await expect(page.locator('[data-testid="leave-submit"]')).toBeDisabled()
})
