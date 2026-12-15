import { describe, it, expect } from "vitest"
import { canCheckin, checkinGateNote } from "@/utils/checkinGate"

// The portal check-in button must only be actionable when the backend says the
// employee may punch from the app that day — an approved Work From Home request
// OR the per-employee "allow portal check-in" exemption (both collapsed into the
// `allowed` flag by hrms.portal_checkin_guard.portal_checkin_status). Office days
// are recorded by the biometric device, so the button is hidden with an
// explanation rather than letting a punch hit the server guard and 500.
describe("checkinGate", () => {
	it("hides the button while the gate status is still loading (null)", () => {
		expect(canCheckin(null)).toBe(false)
		expect(canCheckin(undefined)).toBe(false)
	})

	it("shows the button only when the backend allows it", () => {
		expect(canCheckin({ allowed: true, reason: "wfh-or-exempt" })).toBe(true)
		expect(canCheckin({ allowed: false, reason: "no-wfh" })).toBe(false)
	})

	it("never treats a truthy-but-non-true allowed value as allowed", () => {
		expect(canCheckin({ allowed: "yes" })).toBe(false)
		expect(canCheckin({ allowed: 1 })).toBe(false)
	})

	it("gives no note while loading or when allowed (no flash of explanation)", () => {
		expect(checkinGateNote(null)).toBe("")
		expect(checkinGateNote({ allowed: true })).toBe("")
	})

	it("explains the WFH rule when blocked for lack of an approved request", () => {
		const note = checkinGateNote({ allowed: false, reason: "no-wfh" })
		expect(note).toMatch(/work.from.home/i)
		expect(note).toMatch(/biometric/i)
	})

	it("explains a missing employee profile distinctly", () => {
		const note = checkinGateNote({ allowed: false, reason: "no-employee" })
		expect(note).toMatch(/profile/i)
	})
})
