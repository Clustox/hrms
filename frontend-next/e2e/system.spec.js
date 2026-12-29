import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

const base = {
	"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", designation: "Principal Engineer", department: "Engineering", company: "Clustox", user_id: "hamad@x.com" },
	"hrms.api.has_subordinates": false,
}

test("profile shows the employee details", async ({ page }) => {
	await mockApi(page, base)
	await page.goto("/profile")
	await page.waitForSelector('[data-testid="profile"]')
	await expect(page.locator('[data-testid="profile"]')).toContainText("Hamad Rana")
	await expect(page.locator('[data-testid="profile"]')).toContainText("Clustox")
	await expect(page.locator('[data-testid="signout"]')).toBeVisible()
})

test("notifications lists the user's notification log", async ({ page }) => {
	await mockApi(page, {
		...base,
		"frappe.client.get_list": [{ name: "N1", subject: "<b>Leave approved</b>", creation: "2026-12-01 10:00:00", read: 0 }],
	})
	await page.goto("/notifications")
	await page.waitForSelector('[data-testid="notifications"]')
	await expect(page.locator('[data-testid="notif-item"]')).toContainText("Leave approved")
})

test("command palette opens from the search button, filters, and navigates", async ({ page }) => {
	await mockApi(page, base)
	await page.goto("/profile")
	await page.waitForSelector('[data-testid="profile"]')
	await page.locator('[data-testid="command-k"]').click()
	await page.waitForSelector('[data-testid="cmdk-input"]')
	await page.locator('[data-testid="cmdk-input"]').fill("attend")
	await page.locator('[data-testid="cmdk-input"]').press("Enter")
	await expect(page).toHaveURL(/\/attendance/)
})
