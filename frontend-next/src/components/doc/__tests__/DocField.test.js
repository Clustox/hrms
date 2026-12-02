import { mount } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import DocField from "@/components/doc/DocField.vue"

const mountField = (field, modelValue = "", readOnly = false) =>
	mount(DocField, { props: { field, modelValue, readOnly } })

describe("DocField", () => {
	it("renders a Select with options split on newline", () => {
		const w = mountField({ fieldname: "custom_log_type", fieldtype: "Select", label: "Log type", options: "IN\nOUT" })
		const opts = w.findAll("option")
		const vals = opts.map((o) => o.element.value).filter(Boolean)
		expect(vals).toContain("IN")
		expect(vals).toContain("OUT")
	})

	it("renders a Check as a checkbox reflecting modelValue", () => {
		const w = mountField({ fieldname: "half_day", fieldtype: "Check", label: "Half day" }, 1)
		const box = w.find('input[type="checkbox"]')
		expect(box.exists()).toBe(true)
		expect(box.element.checked).toBe(true)
	})

	it("marks a required field with *", () => {
		const w = mountField({ fieldname: "explanation", fieldtype: "Data", label: "Reason", reqd: 1 })
		expect(w.text()).toContain("*")
	})

	it("disables the control when readOnly", () => {
		const w = mountField({ fieldname: "x", fieldtype: "Data", label: "X" }, "v", true)
		const input = w.find("input, textarea, select")
		expect(input.attributes("disabled")).toBeDefined()
	})
})
