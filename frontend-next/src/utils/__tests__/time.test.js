import { describe, it, expect } from "vitest"
import { fmtDuration, shiftProgress } from "@/utils/time"

describe("fmtDuration", () => {
	it("formats as compact hours+minutes", () => {
		expect(fmtDuration(34692, false)).toBe("9h 38m")
	})
	it("formats as a live clock with seconds", () => {
		expect(fmtDuration(34692, true)).toBe("9:38:12")
	})
	it("never returns NaN for missing input", () => {
		expect(fmtDuration(null, true)).toBe("0:00:00")
	})
})

describe("shiftProgress", () => {
	it("clamps to 100% and reports target reached", () => {
		const p = shiftProgress(10 * 3600, 9 * 3600)
		expect(p.pct).toBe(100)
		expect(p.remainingLabel).toBe("Target reached")
	})
	it("reports remaining time before target", () => {
		const p = shiftProgress(4 * 3600, 9 * 3600)
		expect(p.remainingLabel).toBe("5h 00m to go")
	})
})
