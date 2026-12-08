import { describe, it, expect } from "vitest"
import { coerceOut, coerceIn } from "@/utils/docValues"

describe("coerceOut — value as Frappe expects on save", () => {
	it("Check -> 1/0", () => {
		expect(coerceOut({ fieldtype: "Check" }, true)).toBe(1)
		expect(coerceOut({ fieldtype: "Check" }, false)).toBe(0)
	})
	it("empty Link -> null", () => {
		expect(coerceOut({ fieldtype: "Link" }, "")).toBe(null)
	})
	it("Float coerces numeric strings", () => {
		expect(coerceOut({ fieldtype: "Float" }, "3.5")).toBe(3.5)
	})
	it("empty number -> null", () => {
		expect(coerceOut({ fieldtype: "Currency" }, "")).toBe(null)
	})
	it("Data passes through", () => {
		expect(coerceOut({ fieldtype: "Data" }, "x")).toBe("x")
	})
})

describe("coerceIn — value for the control", () => {
	it("Check -> boolean", () => {
		expect(coerceIn({ fieldtype: "Check" }, 1)).toBe(true)
		expect(coerceIn({ fieldtype: "Check" }, 0)).toBe(false)
	})
	it("others pass through", () => {
		expect(coerceIn({ fieldtype: "Data" }, "x")).toBe("x")
	})
})
