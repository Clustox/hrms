import { mount } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import SelectedDayPanel from "@/components/attendance/SelectedDayPanel.vue"

describe("SelectedDayPanel", () => {
	it("offers to request attendance for a day with no record", async () => {
		const w = mount(SelectedDayPanel, { props: { date: "2026-12-03", row: null } })
		const btn = w.find('[data-testid="request-day-btn"]')
		expect(btn.exists()).toBe(true)
		await btn.trigger("click")
		expect(w.emitted("request-day")[0]).toEqual(["2026-12-03"])
	})

	it("renders check-in and check-out for a full day", () => {
		const w = mount(SelectedDayPanel, {
			props: { date: "2026-12-01", row: { in_time: "2026-12-01 09:00:00", out_time: "2026-12-01 18:00:00", working_hours: 9, status: "Present", in_location: "Office" } },
		})
		expect(w.text()).toContain("9:00")
		expect(w.text()).toContain("6:00")
		expect(w.find('[data-testid="request-day-btn"]').exists()).toBe(false)
	})

	it("shows an in-only (missing punch) day without labelling it Absent", () => {
		const w = mount(SelectedDayPanel, {
			props: { date: "2026-12-02", row: { in_time: "2026-12-02 09:00:00", out_time: null, status: "Missing Punch" } },
		})
		expect(w.text()).toContain("9:00")
		expect(w.text()).not.toContain("Absent")
	})
})
