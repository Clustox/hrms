import { describe, it, expect } from "vitest"
import { attendanceSummary, timesheetCsv, dayTimeline } from "@/utils/attendance"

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
