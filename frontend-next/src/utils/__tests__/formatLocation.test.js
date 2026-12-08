import { describe, it, expect } from "vitest"
import { formatLocation } from "@/utils/attendance"

describe("formatLocation", () => {
	it("collapses a raw geolocation JSON string to a verified/unverified label", () => {
		expect(formatLocation('{"verified":false,"latitude":31.58,"longitude":74.29}')).toBe("Location unverified")
		expect(formatLocation('{"verified":true,"latitude":31.58,"longitude":74.29}')).toBe("Location verified")
	})
	it("accepts an already-parsed object", () => {
		expect(formatLocation({ verified: true, latitude: 1, longitude: 2 })).toBe("Location verified")
	})
	it("passes a plain place name through unchanged", () => {
		expect(formatLocation("Head Office")).toBe("Head Office")
	})
	it("hides empty and unparseable values", () => {
		expect(formatLocation("")).toBe("")
		expect(formatLocation(null)).toBe("")
		expect(formatLocation("{not json")).toBe("")
	})
})
