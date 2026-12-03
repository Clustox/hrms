import { describe, it, expect, beforeEach, afterEach, vi } from "vitest"
import { ref } from "vue"
import { useCheckin } from "@/composables/useCheckin"

// Build a Frappe datetime string ("YYYY-MM-DD HH:MM:SS") for `now` minus `hoursAgo`.
function ago(hoursAgo) {
	const d = new Date(Date.now() - hoursAgo * 3600 * 1000)
	const p = (n) => String(n).padStart(2, "0")
	return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

function mk(rows, todayStr) {
	const timesheet = { data: ref(rows) }
	return useCheckin({ timesheet, employee: ref("EMP-1"), todayISO: ref(todayStr), reload: () => {} })
}

function iso(d) {
	const p = (n) => String(n).padStart(2, "0")
	return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

describe("useCheckin — check-in state", () => {
	beforeEach(() => {
		// Freeze "now" at 01:00 local so an evening punch is "yesterday".
		vi.useFakeTimers()
		vi.setSystemTime(new Date(2026, 11, 4, 1, 0, 0))
	})
	afterEach(() => vi.useRealTimers())

	it("offers Check out for an overnight punch from yesterday (still within the shift window)", () => {
		const today = iso(new Date()) // 2026-12-04
		const yesterday = iso(new Date(Date.now() - 24 * 3600 * 1000)) // 2026-12-03
		// Clocked in at ~21:00 yesterday (4h ago), never clocked out; no row for today yet.
		const { isCheckedIn, nextAction } = mk(
			[{ attendance_date: yesterday, in_time: ago(4), out_time: null }],
			today
		)
		expect(isCheckedIn.value).toBe(true)
		expect(nextAction.value).toBe("out")
	})

	it("treats a lone open punch older than the shift window as a forgotten IN (Check in)", () => {
		const today = iso(new Date())
		const twoDaysAgo = iso(new Date(Date.now() - 48 * 3600 * 1000))
		const { isCheckedIn, nextAction } = mk(
			[{ attendance_date: twoDaysAgo, in_time: ago(40), out_time: null }],
			today
		)
		expect(isCheckedIn.value).toBe(false)
		expect(nextAction.value).toBe("in")
	})

	it("offers Check out for a normal same-day open punch", () => {
		const today = iso(new Date())
		const { isCheckedIn, nextAction } = mk([{ attendance_date: today, in_time: ago(3), out_time: null }], today)
		expect(isCheckedIn.value).toBe(true)
		expect(nextAction.value).toBe("out")
	})

	it("offers Check in when today's punch is already closed (in + out)", () => {
		const today = iso(new Date())
		const { isCheckedIn, nextAction } = mk([{ attendance_date: today, in_time: ago(8), out_time: ago(1) }], today)
		expect(isCheckedIn.value).toBe(false)
		expect(nextAction.value).toBe("in")
	})

	it("offers Check in when there are no rows at all", () => {
		const today = iso(new Date())
		const { isCheckedIn, nextAction } = mk([], today)
		expect(isCheckedIn.value).toBe(false)
		expect(nextAction.value).toBe("in")
	})
})
