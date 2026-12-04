import { describe, it, expect, vi, beforeEach } from "vitest"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
import { call } from "@/data/call"
import { useDoctypeFields, fieldConfig } from "@/composables/useDoctypeFields"

beforeEach(() => call.mockReset())

describe("useDoctypeFields", () => {
	it("loads fields via get_doctype_fields and caches per doctype", async () => {
		call.mockResolvedValue([{ fieldname: "leave_type", fieldtype: "Link" }])
		const { load } = useDoctypeFields()
		await load("Leave Application")
		await load("Leave Application")
		expect(call).toHaveBeenCalledTimes(1)
		expect(call).toHaveBeenCalledWith("hrms.api.get_doctype_fields", { doctype: "Leave Application" })
	})
})

describe("fieldConfig", () => {
	it("Attendance Request is a punch form with the four fields in order", () => {
		const cfg = fieldConfig("Attendance Request")
		expect(cfg.create).toEqual(["from_date", "custom_log_type", "custom_punch_time", "explanation"])
		expect(cfg.reqd).toContain("custom_log_type")
		expect(cfg.relabel.from_date).toBe("Date")
	})
	it("Leave Application shows all meta fields (create = null)", () => {
		expect(fieldConfig("Leave Application").create).toBe(null)
	})
})

import { applyConfig } from "@/composables/useDoctypeFields"
describe("applyConfig", () => {
	const fields = [
		{ fieldname: "a", fieldtype: "Data", label: "a" },
		{ fieldname: "b", fieldtype: "Data", label: "b" },
		{ fieldname: "c", fieldtype: "Data", label: "c" },
	]
	it("filters to create[], orders, relabels, sets reqd + readOnly", () => {
		const out = applyConfig(fields, { create: ["b", "a"], relabel: { a: "A" }, reqd: ["a"], readOnly: ["b"], order: ["b", "a"] })
		expect(out.map((f) => f.fieldname)).toEqual(["b", "a"])
		expect(out.find((f) => f.fieldname === "a").label).toBe("A")
		expect(out.find((f) => f.fieldname === "a").reqd).toBeTruthy()
		expect(out.find((f) => f.fieldname === "b").read_only).toBeTruthy()
	})
	it("create=null keeps all fields", () => {
		expect(applyConfig(fields, { create: null, relabel: {}, reqd: [], readOnly: [], order: [] }).length).toBe(3)
	})
})
