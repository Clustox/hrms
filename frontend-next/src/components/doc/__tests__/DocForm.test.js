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
