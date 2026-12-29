import { describe, it, expect } from "vitest"
import { workingDaysBetween } from "@/utils/workingDays"

describe("workingDaysBetween", () => {
	it("excludes weekends and public holidays, inclusive range", () => {
		// 2026-12-04 Fri .. 2026-12-08 Tue; Sat/Sun excluded, 08 is a holiday.
		expect(workingDaysBetween("2026-12-04", "2026-12-08", ["2026-12-08"])).toBe(2)
	})
	it("counts a single working day as 1", () => {
		expect(workingDaysBetween("2026-12-04", "2026-12-04", [])).toBe(1)
	})
	it("returns 0 for a weekend-only span", () => {
		expect(workingDaysBetween("2026-12-05", "2026-12-06", [])).toBe(0)
	})
})
