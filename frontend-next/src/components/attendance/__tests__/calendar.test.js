import { mount } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import MonthCalendar from "@/components/attendance/MonthCalendar.vue"

function make() {
	return mount(MonthCalendar, {
		props: {
			year: 2026,
			month0: 11,
			todayISO: "2026-12-02",
			holidays: ["2026-12-25"],
			rowsByDate: { "2026-12-01": { status: "Present", working_hours: 9 } },
		},
	})
}

describe("MonthCalendar", () => {
	it("styles cells by status", () => {
		const w = make()
		expect(w.find('[data-date="2026-12-01"]').attributes("data-status")).toBe("present")
		expect(w.find('[data-date="2026-12-25"]').attributes("data-status")).toBe("holiday")
	})
	it("emits select with the clicked day's date", async () => {
		const w = make()
		await w.find('[data-date="2026-12-01"]').trigger("click")
		expect(w.emitted("select")[0]).toEqual(["2026-12-01"])
	})
})
