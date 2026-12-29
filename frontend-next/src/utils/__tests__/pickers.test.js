import { describe, it, expect } from "vitest"
import {
	parseYMD,
	ymd,
	fmtDateDisplay,
	monthGrid,
	addMonths,
	from24h,
	to24h,
	fmtTimeDisplay,
} from "@/utils/pickers"

describe("parseYMD / ymd", () => {
	it("parses an ISO date into parts", () => {
		expect(parseYMD("2026-12-16")).toEqual({ y: 2026, m: 12, d: 16 })
	})
	it("returns null for junk", () => {
		expect(parseYMD("")).toBeNull()
		expect(parseYMD("16/12/2026")).toBeNull()
	})
	it("formats parts back to a zero-padded ISO date", () => {
		expect(ymd(2026, 12, 16)).toBe("2026-12-16")
		expect(ymd(2026, 1, 5)).toBe("2026-01-05")
	})
})

describe("fmtDateDisplay", () => {
	it("renders a human date with weekday", () => {
		expect(fmtDateDisplay("2026-12-16")).toBe("Wed, 16 Dec 2026")
	})
	it("is empty for no value", () => {
		expect(fmtDateDisplay("")).toBe("")
	})
})

describe("monthGrid (Monday-first, 6 weeks)", () => {
	const g = monthGrid(2026, 12)
	it("starts the grid on the Monday on/before the 1st", () => {
		expect(g[0][0]).toEqual({ y: 2026, m: 11, d: 30, inMonth: false })
		expect(g[0][1]).toEqual({ y: 2026, m: 12, d: 1, inMonth: true })
	})
	it("places the 16th at week 2, Wednesday", () => {
		expect(g[2][2]).toEqual({ y: 2026, m: 12, d: 16, inMonth: true })
	})
	it("always has 6 weeks of 7 days", () => {
		expect(g).toHaveLength(6)
		expect(g.every((w) => w.length === 7)).toBe(true)
	})
})

describe("addMonths", () => {
	it("rolls forward across a year boundary", () => {
		expect(addMonths(2026, 12, 1)).toEqual({ year: 2027, month: 1 })
	})
	it("rolls backward across a year boundary", () => {
		expect(addMonths(2026, 1, -1)).toEqual({ year: 2025, month: 12 })
	})
})

describe("from24h / to24h (12h <-> 24h, the midnight/noon boundary)", () => {
	it("reads just-after-midnight as 12 AM", () => {
		expect(from24h("00:20:09")).toEqual({ hour12: 12, minute: 20, ampm: "AM" })
	})
	it("reads noon as 12 PM", () => {
		expect(from24h("12:20")).toEqual({ hour12: 12, minute: 20, ampm: "PM" })
	})
	it("reads an afternoon time", () => {
		expect(from24h("13:05")).toEqual({ hour12: 1, minute: 5, ampm: "PM" })
	})
	it("returns null for an out-of-range time", () => {
		expect(from24h("25:00")).toBeNull()
		expect(from24h("")).toBeNull()
	})
	it("writes 12 AM back to 00 and 12 PM to 12", () => {
		expect(to24h(12, 20, "AM")).toBe("00:20")
		expect(to24h(12, 20, "PM")).toBe("12:20")
	})
	it("writes afternoon hours into 24h", () => {
		expect(to24h(1, 5, "PM")).toBe("13:05")
		expect(to24h(9, 0, "AM")).toBe("09:00")
	})
	it("returns null for an impossible 12h input", () => {
		expect(to24h(13, 0, "AM")).toBeNull()
		expect(to24h(0, 0, "AM")).toBeNull()
	})
})

describe("fmtTimeDisplay", () => {
	it("renders a 24h string as a 12h label", () => {
		expect(fmtTimeDisplay("00:20")).toBe("12:20 AM")
		expect(fmtTimeDisplay("13:05")).toBe("1:05 PM")
	})
})
