import { describe, it, expect } from "vitest"
import { attendanceSummary, timesheetCsv, dayTimeline, missedPunchDay, weekStart } from "@/utils/attendance"

describe("attendanceSummary", () => {
	it("is NaN-safe for an empty month", () => {
		const s = attendanceSummary([], 0)
		expect(s.pct).toBe(0)
		expect(s.present).toBe(0)
	})
	it("counts present/absent and averages worked hours", () => {
		const s = attendanceSummary(
			[
				{ attendance_date: "2026-12-01", status: "Present", working_hours: 9 },
				{ attendance_date: "2026-12-02", status: "Absent", working_hours: 0 },
			],
			2
		)
		expect(s.present).toBe(1)
		expect(s.absent).toBe(1)
		expect(s.pct).toBe(50)
		expect(s.avgHours).toBeCloseTo(9)
	})
})

describe("timesheetCsv", () => {
	it("builds a BOM CSV with a header and one escaped data row", () => {
		const csv = timesheetCsv([
			{ attendance_date: "2026-12-01", in_time: "2026-12-01 09:00:00", out_time: null, working_hours: 0, status: "Missing Punch" },
		])
		expect(csv.startsWith("﻿")).toBe(true)
		const lines = csv.replace("﻿", "").trim().split("\r\n")
		expect(lines[0]).toContain("Date")
		expect(lines[1]).toContain("0h 00m")
		expect(lines.length).toBe(2)
	})
})

describe("dayTimeline", () => {
	it("positions check-in/out on the 8:00–24:00 bar", () => {
		const t1 = dayTimeline({ in_time: "2026-12-01 08:00:00" })
		expect(t1.hasIn).toBe(true)
		expect(t1.inPct).toBe(0)
		const t2 = dayTimeline({ in_time: "2026-12-01 08:00:00", out_time: "2026-12-02 00:00:00" })
		expect(t2.outPct).toBe(100)
	})
})

describe("missedPunchDay", () => {
	// Thursday 3 Dec 2026; this week's past weekdays are Mon 30 Nov, Tue 1 Dec, Wed 2 Dec.
	const now = new Date(2026, 11, 3)
	const today = "2026-12-03"

	it("flags the first past weekday with no attendance record", () => {
		expect(missedPunchDay([], [], now, today)).toBe("Mon 30")
	})
	it("returns null when there is no employee data to judge (caller gates, but empty is safe)", () => {
		// a fully-covered week → nothing to fix
		const rows = [
			{ attendance_date: "2026-11-30", status: "Present", in_time: "2026-11-30 09:00:00" },
			{ attendance_date: "2026-12-01", status: "Work From Home" },
			{ attendance_date: "2026-12-02", status: "On Leave" },
		]
		expect(missedPunchDay(rows, [], now, today)).toBe(null)
	})
	it("does NOT flag a public holiday as a missed punch", () => {
		// Mon 30 is a holiday → skip it; Tue 1 has no record → that's the first real miss
		expect(missedPunchDay([], ["2026-11-30"], now, today)).toBe("Tue 1")
	})
	it("does NOT flag an approved-leave day", () => {
		const rows = [{ attendance_date: "2026-11-30", status: "On Leave" }]
		expect(missedPunchDay(rows, [], now, today)).toBe("Tue 1")
	})
	it("treats a day with a check-in as covered even without a worked status", () => {
		const rows = [{ attendance_date: "2026-11-30", in_time: "2026-11-30 09:12:00" }]
		expect(missedPunchDay(rows, [], now, today)).toBe("Tue 1")
	})
	it("never flags today or future days", () => {
		// only today/future have gaps; all past days covered → null
		const rows = [
			{ attendance_date: "2026-11-30", status: "Present" },
			{ attendance_date: "2026-12-01", status: "Present" },
			{ attendance_date: "2026-12-02", status: "Present" },
		]
		expect(missedPunchDay(rows, [], now, today)).toBe(null)
	})
})

describe("weekStart", () => {
	it("returns the Monday of the current week (can be in the previous month)", () => {
		// Thu 3 Dec 2026 → Mon 30 Nov 2026
		const m = weekStart(new Date(2026, 11, 3))
		expect(m.getFullYear()).toBe(2026)
		expect(m.getMonth()).toBe(10) // November
		expect(m.getDate()).toBe(30)
	})
	it("returns the same Monday when now IS Monday", () => {
		const m = weekStart(new Date(2026, 11, 7)) // Mon 7 Dec
		expect(m.getDate()).toBe(7)
		expect(m.getMonth()).toBe(11)
	})
	it("maps Sunday back to the week's Monday", () => {
		const m = weekStart(new Date(2026, 11, 6)) // Sun 6 Dec
		expect(m.getDate()).toBe(30) // Mon 30 Nov
		expect(m.getMonth()).toBe(10)
	})
})
