import { test, expect } from "@playwright/test"
import { mockApi } from "./_mock.js"

test("people hub renders policies, processes and contacts", async ({ page }) => {
	await mockApi(page, {
		"hrms.api.get_current_employee_info": { name: "CT-1", employee_name: "Hamad Rana", user_id: "h@x" },
		"hrms.api.has_subordinates": false,
		"hrms.people_hub.api.get_hub": {
			settings: { tagline: "Everything you need" },
			policies: [{ name: "P1", title: "Leave Policy", summary: "How leave works" }],
			processes: [{ name: "PR1", title: "Onboarding", summary: "Your first week" }],
			contacts: [{ name: "C1", contact_name: "Faryal Butt", role: "HR Lead", department: "People" }],
		},
	})
	await page.goto("/people-hub")
	await page.waitForSelector('[data-testid="people-hub"]')
	await expect(page.locator('[data-testid="policy"]')).toContainText("Leave Policy")
	await expect(page.locator('[data-testid="process"]')).toContainText("Onboarding")
	await expect(page.locator('[data-testid="contact"]')).toContainText("Faryal Butt")
})
