import { describe, it, expect } from "vitest"
import { toCsv } from "@/data/reports"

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
