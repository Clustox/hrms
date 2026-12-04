import { describe, it, expect } from "vitest"
import { toCsv, isoDate } from "@/data/reports"

describe("toCsv", () => {
	it("joins columns and rows with newlines", () => {
		const csv = toCsv(["Name", "Days"], [["Alice", 3], ["Bob", 5]])
		expect(csv).toBe("Name,Days\nAlice,3\nBob,5")
	})

	it("quotes values containing commas, quotes or newlines", () => {
		const csv = toCsv(["Name", "Note"], [["Smith, John", 'He said "hi"'], ["Multi", "a\nb"]])
		expect(csv).toBe('Name,Note\n"Smith, John","He said ""hi"""\nMulti,"a\nb"')
	})

	it("renders null and undefined as empty cells", () => {
		const csv = toCsv(["A", "B"], [[null, undefined]])
		expect(csv).toBe("A,B\n,")
	})

	it("returns just the header when there are no rows", () => {
		expect(toCsv(["A", "B"], [])).toBe("A,B")
	})
})

describe("isoDate", () => {
	it("formats a date from its local components", () => {
		expect(isoDate(new Date(2026, 11, 1))).toBe("2026-12-01")
		expect(isoDate(new Date(2026, 0, 9))).toBe("2026-01-09")
	})

	it("does not drift to the previous day at local midnight (UTC+ regression)", () => {
		// A local-midnight date must serialize to that same calendar day, even
		// though its UTC instant falls on the previous day in a positive-offset
		// zone. toISOString() would return 2026-11-30 here; isoDate must not.
		const localMidnight = new Date(2026, 11, 1, 0, 0, 0)
		expect(isoDate(localMidnight)).toBe("2026-12-01")
	})
})
