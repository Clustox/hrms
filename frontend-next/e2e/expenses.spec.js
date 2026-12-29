import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const base = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", company: "Clustox", user_id: "h@x" },
	"hrms.api.has_subordinates": false,
}

test("expenses screen lists claims and submits with a required expense type", async ({ page }) => {
	await mockApi(page, {
		...base,
		// Expense Claim list vs Expense Claim Type list share the method — distinguish by doctype
		"frappe.client.get_list": (p) =>
			p.doctype === "Expense Claim Type"
				? [{ name: "Travel" }, { name: "Food" }]
				: [{ name: "EXP-1", posting_date: "2026-11-20", total_claimed_amount: 4500, status: "Submitted" }],
		"frappe.client.insert": { name: "EXP-NEW" },
	})
	await page.goto("/expenses")
	await page.waitForSelector('[data-testid="expenses"]')
	await expect(page.locator('[data-testid="expense-item"]')).toContainText("4,500")

	await page.getByText("New expense").click()
	await page.waitForSelector('[data-testid="exp-submit"]')
	// the required expense type is populated and defaulted
	await expect(page.locator('[data-testid="exp-type"]')).toHaveValue("Travel")
	await page.locator('[data-testid="exp-amount"]').fill("1200")
	await page.locator('[data-testid="exp-date"]').fill("2026-12-03")
	await page.locator('[data-testid="exp-submit"]').click()
	await expect(page.locator("body")).toContainText("Expense claim submitted")
})

test("approved-but-unpaid claims show under the Approved filter, not Pending", async ({ page }) => {
	await mockApi(page, {
		...base,
		"frappe.client.get_list": (p) =>
			p.doctype === "Expense Claim Type"
				? [{ name: "Travel" }]
				: [
						// workflow status "Unpaid" but approval_status "Approved" -> belongs under Approved
						{ name: "EXP-A", posting_date: "2026-11-20", total_claimed_amount: 4500, status: "Unpaid", approval_status: "Approved" },
						// awaiting approval
						{ name: "EXP-D", posting_date: "2026-11-21", total_claimed_amount: 300, status: "Draft", approval_status: "Draft" },
				  ],
	})
	await page.goto("/expenses")
	await page.waitForSelector('[data-testid="expenses"]')
	await expect(page.locator('[data-testid="expense-item"]')).toHaveCount(2)

	await page.locator('[data-testid="filter-approved"]').click()
	await expect(page.locator('[data-testid="expense-item"]')).toHaveCount(1)
	await expect(page.locator('[data-testid="expense-item"]')).toContainText("4,500")

	await page.locator('[data-testid="filter-pending"]').click()
	await expect(page.locator('[data-testid="expense-item"]')).toHaveCount(1)
	await expect(page.locator('[data-testid="expense-item"]')).toContainText("300")
})
