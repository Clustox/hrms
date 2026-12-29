import { describe, it, expect } from "vitest"
import { maskAccount, profileCompleteness, tenureYears } from "@/utils/profile"

describe("maskAccount", () => {
	it("masks all but the last 4 digits, grouped", () => {
		expect(maskAccount("144323459491")).toBe("•••• 9491")
	})
	it("returns empty for blank/nullish", () => {
		expect(maskAccount("")).toBe("")
		expect(maskAccount(null)).toBe("")
		expect(maskAccount(undefined)).toBe("")
	})
	it("leaves a short value as-is (nothing to hide)", () => {
		expect(maskAccount("12")).toBe("12")
	})
	it("honours a custom visible count", () => {
		expect(maskAccount("12345678", 2)).toBe("•••• 78")
	})
})

describe("profileCompleteness", () => {
	it("is 0 for an empty employee", () => {
		expect(profileCompleteness({})).toBe(0)
		expect(profileCompleteness(null)).toBe(0)
	})
	it("is 100 when every signal is present", () => {
		const e = {
			date_of_birth: "1990-01-01", gender: "Male", personal_email: "a@b.c",
			cell_number: "0300", marital_status: "Single", current_address: "A",
			person_to_be_contacted: "X", emergency_phone_number: "0301", bank_name: "Bank",
			education: [{ qualification: "BS" }], external_work_history: [{ company_name: "Acme" }],
		}
		expect(profileCompleteness(e)).toBe(100)
	})
	it("counts empty child tables as not filled", () => {
		const e = { date_of_birth: "1990-01-01", education: [], external_work_history: [] }
		// 1 of 11 signals -> 9%
		expect(profileCompleteness(e)).toBe(9)
	})
})

describe("tenureYears", () => {
	it("returns whole years since joining", () => {
		expect(tenureYears("2018-07-01", new Date("2026-12-03"))).toBe(8)
	})
	it("does not count a year that hasn't completed yet", () => {
		expect(tenureYears("2018-12-31", new Date("2026-12-03"))).toBe(7)
	})
	it("returns null for missing/invalid dates", () => {
		expect(tenureYears("")).toBe(null)
		expect(tenureYears("not-a-date")).toBe(null)
	})
})
