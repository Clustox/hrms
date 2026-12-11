import { describe, it, expect } from "vitest"
import { iconPath, DEFAULT_ICON } from "@/utils/peopleHubIcons"

describe("iconPath", () => {
	it("returns a non-empty path for a known key", () => {
		expect(iconPath("Medical").length).toBeGreaterThan(0)
		expect(iconPath("Onboarding").length).toBeGreaterThan(0)
	})
	it("returns the default for empty / unknown keys", () => {
		expect(iconPath("")).toBe(DEFAULT_ICON)
		expect(iconPath(undefined)).toBe(DEFAULT_ICON)
		expect(iconPath("Nonsense")).toBe(DEFAULT_ICON)
	})
	it("covers the PDF's eight policy/process icons", () => {
		for (const k of ["Medical", "Leave", "Meal", "Loan", "Onboarding", "Exit", "Reimbursement", "Probation"]) {
			expect(iconPath(k)).not.toBe(DEFAULT_ICON)
		}
	})
})
