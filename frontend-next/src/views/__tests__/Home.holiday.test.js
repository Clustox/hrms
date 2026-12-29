import { readFileSync } from "node:fs"
import { resolve } from "node:path"
import { describe, it, expect } from "vitest"

// Upcoming holidays were moved to the People Hub (Faryal's request, 2026-12-29).
// The Home page must no longer show the "Next public holiday" banner. The
// holidays resource itself stays — the attendance calendar/working-days logic
// still needs holiday dates — so we only assert the banner markup is gone.
describe("Home page", () => {
	const src = readFileSync(resolve(process.cwd(), "src/views/Home.vue"), "utf8")

	it("no longer renders the next-public-holiday banner", () => {
		expect(src).not.toContain("Next public holiday")
		expect(src).not.toMatch(/\bnextHoliday\b/)
	})

	it("still loads the holidays resource for the calendar", () => {
		expect(src).toContain("get_holidays_for_employee")
	})
})
