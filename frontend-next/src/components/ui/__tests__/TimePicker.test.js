import { mount } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import TimePicker from "@/components/ui/TimePicker.vue"

describe("TimePicker", () => {
	it("loads a 24h value as 12h + AM/PM", () => {
		const w = mount(TimePicker, { props: { modelValue: "00:20", testid: "t" } })
		expect(w.find('[data-testid="t-hour"]').element.value).toBe("12")
		expect(w.find('[data-testid="t-minute"]').element.value).toBe("20")
		expect(w.find('[data-testid="t-am"]').attributes("aria-pressed")).toBe("true")
	})

	it("loads an afternoon value with PM selected", () => {
		const w = mount(TimePicker, { props: { modelValue: "13:05", testid: "t" } })
		expect(w.find('[data-testid="t-hour"]').element.value).toBe("1")
		expect(w.find('[data-testid="t-minute"]').element.value).toBe("05")
		expect(w.find('[data-testid="t-pm"]').attributes("aria-pressed")).toBe("true")
	})

	it("emits 00:20 for 12:20 AM (the midnight case) and 12:20 for PM", async () => {
		const w = mount(TimePicker, { props: { modelValue: "", testid: "t" } })
		await w.find('[data-testid="t-hour"]').setValue("12")
		await w.find('[data-testid="t-minute"]').setValue("20")
		await w.find('[data-testid="t-am"]').trigger("click")
		const emits = w.emitted("update:modelValue")
		expect(emits[emits.length - 1]).toEqual(["00:20"])
		await w.find('[data-testid="t-pm"]').trigger("click")
		const emits2 = w.emitted("update:modelValue")
		expect(emits2[emits2.length - 1]).toEqual(["12:20"])
	})

	it("emits '' while the time is incomplete", async () => {
		const w = mount(TimePicker, { props: { modelValue: "", testid: "t" } })
		await w.find('[data-testid="t-hour"]').setValue("9")
		const emits = w.emitted("update:modelValue")
		expect(emits[emits.length - 1]).toEqual([""])
	})
})
