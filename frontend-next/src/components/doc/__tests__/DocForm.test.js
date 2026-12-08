import { mount } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import DocForm from "@/components/doc/DocForm.vue"

const fields = [
	{ fieldname: "leave_type", fieldtype: "Data", label: "Leave type" },
	{ fieldname: "half_day", fieldtype: "Check", label: "Half day" },
	{ fieldname: "description", fieldtype: "Text", label: "Reason", reqd: 1 },
]

describe("DocForm", () => {
	it("renders one DocField per visible field", () => {
		const w = mount(DocForm, { props: { fields, modelValue: {} } })
		expect(w.findAllComponents({ name: "DocField" }).length).toBe(3)
	})

	it("emits submit with coerced values (Check -> 1)", async () => {
		const w = mount(DocForm, { props: { fields, modelValue: { half_day: true, leave_type: "Annual" } } })
		await w.find("form").trigger("submit.prevent")
		const payload = w.emitted("submit")[0][0]
		expect(payload.half_day).toBe(1)
		expect(payload.leave_type).toBe("Annual")
	})

	it("hides the submit button when readOnly", () => {
		const w = mount(DocForm, { props: { fields, modelValue: {}, readOnly: true } })
		expect(w.find('[data-testid="docform-submit"]').exists()).toBe(false)
	})
})

describe("DocForm depends_on", () => {
	const dfFields = [
		{ fieldname: "half_day", fieldtype: "Check", label: "Half day" },
		{ fieldname: "half_day_date", fieldtype: "Date", label: "Half day date", depends_on: "eval:doc.half_day" },
	]
	it("hides a depends_on field when its condition is falsy", () => {
		const w = mount(DocForm, { props: { fields: dfFields, modelValue: { half_day: 0 } } })
		expect(w.findAllComponents({ name: "DocField" }).length).toBe(1)
	})
	it("shows it when truthy", () => {
		const w = mount(DocForm, { props: { fields: dfFields, modelValue: { half_day: 1 } } })
		expect(w.findAllComponents({ name: "DocField" }).length).toBe(2)
	})
	it("omits a hidden depends_on field from the submit payload", async () => {
		const w = mount(DocForm, { props: { fields: dfFields, modelValue: { half_day: 0, half_day_date: "2026-12-07" } } })
		await w.find("form").trigger("submit.prevent")
		const payload = w.emitted("submit")[0][0]
		expect("half_day_date" in payload).toBe(false)
	})
})
