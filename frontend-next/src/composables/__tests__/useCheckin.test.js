import { describe, it, expect, beforeEach, afterEach, vi } from "vitest"
import { ref, nextTick } from "vue"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
vi.mock("@/data/toastBus", () => ({ toastBus: { emit: vi.fn() } }))

import { call } from "@/data/call"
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

describe("useCheckin — confirm-before-record flow", () => {
	beforeEach(() => {
		call.mockReset()
	})

	it("requestToggle opens a confirmation prompt and records NOTHING yet", () => {
		const c = mk([], iso(new Date()))
		expect(c.promptOpen.value).toBe(false)
		c.requestToggle()
		expect(c.promptOpen.value).toBe(true)
		expect(c.promptAction.value).toBe("in") // no open punch → checking in
		expect(call).not.toHaveBeenCalled() // nothing recorded until the user confirms
	})

	it("confirm records the punch WITHOUT a client-supplied time (server stamps it) and closes the prompt", async () => {
		call.mockResolvedValue({ name: "EMP-CKIN-1", time: "2026-12-04 01:00:05" })
		const c = mk([], iso(new Date()))
		c.requestToggle()
		await c.confirm()
		await nextTick()
		expect(call).toHaveBeenCalledTimes(1)
		const [method, args] = call.mock.calls[0]
		expect(method).toBe("frappe.client.insert")
		expect(args.doc.doctype).toBe("Employee Checkin")
		expect(args.doc.log_type).toBe("IN")
		// the recorded time must come from the server, never the browser clock
		expect(args.doc).not.toHaveProperty("time")
		expect(c.promptOpen.value).toBe(false)
		expect(c.error.value).toBe("")
	})

	it("confirm failure keeps the prompt OPEN with a visible error and does NOT show a checked-in state", async () => {
		call.mockRejectedValue(new Error("Network error — check your connection"))
		const c = mk([], iso(new Date()))
		c.requestToggle()
		await c.confirm()
		await nextTick()
		expect(c.promptOpen.value).toBe(true) // stays open so the failure can't be missed
		expect(c.error.value).toMatch(/network error/i)
		expect(c.isCheckedIn.value).toBe(false) // no optimistic "checked in" on failure
	})

	it("cancel closes the prompt and records nothing", () => {
		const c = mk([], iso(new Date()))
		c.requestToggle()
		c.cancel()
		expect(c.promptOpen.value).toBe(false)
		expect(call).not.toHaveBeenCalled()
	})
})
