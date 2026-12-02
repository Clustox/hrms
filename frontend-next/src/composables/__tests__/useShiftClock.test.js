import { describe, it, expect } from "vitest"
import { useShiftClock } from "@/composables/useShiftClock"

describe("useShiftClock", () => {
	it("handles no check-in without NaN", () => {
		const c = useShiftClock(null)
		expect(c.checkedIn.value).toBe(false)
		expect(c.elapsed.value).toBe(0)
		expect(c.clock.value).toBe("0:00:00")
	})

	it("computes elapsed from a check-in time", () => {
		const twoHoursAgo = new Date(Date.now() - 2 * 3600 * 1000).toISOString()
		const c = useShiftClock({ time: twoHoursAgo })
		expect(c.checkedIn.value).toBe(true)
		expect(c.elapsed.value).toBeGreaterThanOrEqual(2 * 3600 - 2)
		expect(c.clock.value.startsWith("2:")).toBe(true)
	})
})
