import { mount } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import DatePicker from "@/components/ui/DatePicker.vue"

describe("DatePicker", () => {
	it("shows the selected date formatted, and a placeholder when empty", () => {
		const w = mount(DatePicker, { props: { modelValue: "2026-12-16", placeholder: "Pick a day" } })
		expect(w.text()).toContain("Wed, 16 Dec 2026")
		const empty = mount(DatePicker, { props: { modelValue: "", placeholder: "Pick a day" } })
		expect(empty.text()).toContain("Pick a day")
	})

	it("opens the calendar and selects a day, emitting an ISO date", async () => {
		const w = mount(DatePicker, { props: { modelValue: "2026-12-16" } })
		expect(w.find('[data-testid="datepicker-panel"]').exists()).toBe(false)
		await w.find("button").trigger("click")
		expect(w.find('[data-testid="datepicker-panel"]').exists()).toBe(true)
		await w.find('[data-testid="day-17"]').trigger("click")
		expect(w.emitted("update:modelValue")[0]).toEqual(["2026-12-17"])
		expect(w.find('[data-testid="datepicker-panel"]').exists()).toBe(false)
	})

	it("disables days before min", async () => {
		const w = mount(DatePicker, { props: { modelValue: "2026-12-16", min: "2026-12-10" } })
		await w.find("button").trigger("click")
		expect(w.find('[data-testid="day-9"]').attributes("disabled")).toBeDefined()
		expect(w.find('[data-testid="day-11"]').attributes("disabled")).toBeUndefined()
	})

	it("navigates months", async () => {
		const w = mount(DatePicker, { props: { modelValue: "2026-12-16" } })
		await w.find("button").trigger("click")
		expect(w.text()).toContain("Dec 2026")
		await w.find('[aria-label="Next month"]').trigger("click")
		expect(w.text()).toContain("Jan 2027")
		await w.find('[aria-label="Previous month"]').trigger("click")
		await w.find('[aria-label="Previous month"]').trigger("click")
		expect(w.text()).toContain("Nov 2026")
	})
})
