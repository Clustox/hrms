import { describe, it, expect } from "vitest"
import { leaveRequestSummary } from "@/utils/leave"

describe("leaveRequestSummary", () => {
	it("counts working days and balance after", () => {
		// 2026-12-04 Fri .. 2026-12-08 Tue (Sat/Sun excluded) = 3 working days
		const s = leaveRequestSummary({ from: "2026-12-04", to: "2026-12-08", holidays: [], balance: 10 })
		expect(s.workingDays).toBe(3)
		expect(s.balanceAfter).toBe(7)
		expect(s.over).toBe(false)
	})
	it("treats a single half-day as 0.5", () => {
		const s = leaveRequestSummary({ from: "2026-12-04", to: "2026-12-04", holidays: [], balance: 10, halfDay: true })
		expect(s.workingDays).toBe(0.5)
		expect(s.balanceAfter).toBe(9.5)
	})
	it("flags an over-balance request", () => {
		const s = leaveRequestSummary({ from: "2026-12-04", to: "2026-12-08", holidays: [], balance: 1 })
		expect(s.over).toBe(true)
	})
})
