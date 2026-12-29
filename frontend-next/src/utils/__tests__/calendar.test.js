import { describe, it, expect } from "vitest"
import { buildMonthGrid } from "@/utils/calendar"

describe("buildMonthGrid", () => {
	const weeks = buildMonthGrid(2026, 11, {
		todayISO: "2026-12-02",
		holidays: ["2026-12-25"],
		rowsByDate: { "2026-12-01": { status: "Present", working_hours: 9 } },
	})
	const byDate = Object.fromEntries(
		weeks
			.flat()
			.filter(Boolean)
			.map((c) => [c.date, c])
	)

	it("maps a present day with no date off-by-one", () => {
		expect(byDate["2026-12-01"].status).toBe("present")
		expect(byDate["2026-12-01"].date).toBe("2026-12-01")
	})
	it("marks holidays, today, and weekends", () => {
		expect(byDate["2026-12-25"].isHoliday).toBe(true)
		expect(byDate["2026-12-25"].status).toBe("holiday")
		expect(byDate["2026-12-02"].isToday).toBe(true)
		expect(byDate["2026-12-05"].isWeekend).toBe(true) // Dec 5 2026 is Saturday
	})
	it("pads to whole Monday-first weeks", () => {
		expect(weeks.every((w) => w.length === 7)).toBe(true)
		// first column is Monday: the leading pad before Tue Dec 1 is one null
		expect(weeks[0][0]).toBeNull()
		expect(weeks[0][1].date).toBe("2026-12-01")
	})
})
