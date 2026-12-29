import { describe, it, expect } from "vitest"
import { fmtDuration, shiftProgress, parseFrappeDateTime, punchPreview } from "@/utils/time"

describe("parseFrappeDateTime", () => {
	it("parses Frappe's space-separated datetime by components (Safari-safe)", () => {
		const d = parseFrappeDateTime("2026-12-02 09:30:15")
		expect(d).toBeInstanceOf(Date)
		expect(Number.isNaN(d.getTime())).toBe(false)
		expect(d.getFullYear()).toBe(2026)
		expect(d.getHours()).toBe(9)
		expect(d.getMinutes()).toBe(30)
	})
	it("returns null for empty input", () => {
		expect(parseFrappeDateTime(null)).toBeNull()
	})
})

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

describe("punchPreview", () => {
	it("renders a just-after-midnight time as 12:20 AM (the overnight-checkout trap)", () => {
		expect(punchPreview("2026-12-16", "00:20:09", "Check-out")).toBe("Check-out · Wed 16 Dec · 12:20 AM")
	})
	it("renders noon as 12:20 PM so AM/PM is explicit", () => {
		expect(punchPreview("2026-12-16", "12:20", "Check-out")).toBe("Check-out · Wed 16 Dec · 12:20 PM")
	})
	it("handles the 12 o'clock boundaries: midnight is AM, noon is PM", () => {
		expect(punchPreview("2026-12-16", "00:00", "Check-in")).toBe("Check-in · Wed 16 Dec · 12:00 AM")
		expect(punchPreview("2026-12-16", "12:00", "Check-in")).toBe("Check-in · Wed 16 Dec · 12:00 PM")
	})
	it("accepts HH:MM without seconds", () => {
		expect(punchPreview("2026-12-17", "09:05", "Check-in")).toBe("Check-in · Thu 17 Dec · 9:05 AM")
	})
	it("returns '' until both date and time are present", () => {
		expect(punchPreview("2026-12-16", "", "Check-out")).toBe("")
		expect(punchPreview("", "09:00", "Check-out")).toBe("")
	})
	it("returns '' for an out-of-range time", () => {
		expect(punchPreview("2026-12-16", "25:00", "Check-out")).toBe("")
	})
})
