import { describe, it, expect } from "vitest"
import { resolveHubLink, realContacts, peopleTeam, directoryDepartments, upcomingHolidays } from "@/utils/peopleHub"

describe("resolveHubLink", () => {
	it("maps an app path to an in-app route, stripping either mount prefix", () => {
		expect(resolveHubLink("/hrms_next/leaves")).toEqual({ external: false, to: "/leaves" })
		expect(resolveHubLink("/hrms/leaves")).toEqual({ external: false, to: "/leaves" }) // legacy-authored
		expect(resolveHubLink("/leaves")).toEqual({ external: false, to: "/leaves" })
	})
	it("treats http(s) and private file URLs as external", () => {
		expect(resolveHubLink("https://x.com/p")).toEqual({ external: true, href: "https://x.com/p" })
		expect(resolveHubLink("/private/files/policy.pdf")).toEqual({ external: true, href: "/private/files/policy.pdf" })
	})
	it("returns null for an empty url", () => {
		expect(resolveHubLink("")).toBeNull()
		expect(resolveHubLink(null)).toBeNull()
	})
})

describe("realContacts", () => {
	it("drops Administrator / test seed rows, keeps real people", () => {
		const out = realContacts([
			{ person_name: "Sana Khan", email: "sana@clustox.com", role: "HR Lead" },
			{ person_name: "Administrator", email: "administrator", role: "System" },
			{ person_name: "Test Admin", email: "admin@example.com", role: "Admin" },
		])
		expect(out.map((c) => c.person_name)).toEqual(["Sana Khan"])
	})
})

describe("peopleTeam", () => {
	it("splits HR into head + members", () => {
		const r = peopleTeam([
			{ name: "a", department: "HR", is_head: 0 },
			{ name: "b", department: "HR", is_head: 1 },
			{ name: "c", department: "IT", is_head: 0 },
		])
		expect(r.head.name).toBe("b")
		expect(r.members.map((m) => m.name)).toEqual(["a"])
	})
	it("no head → head null, all HR are members", () => {
		const r = peopleTeam([{ name: "a", department: "HR", is_head: 0 }])
		expect(r.head).toBeNull()
		expect(r.members.map((m) => m.name)).toEqual(["a"])
	})
	it("no HR contacts → empty", () => {
		const r = peopleTeam([{ name: "c", department: "IT" }])
		expect(r.head).toBeNull()
		expect(r.members).toEqual([])
	})
	it("multiple heads → first is head, rest are members", () => {
		const r = peopleTeam([
			{ name: "h1", department: "HR", is_head: 1 },
			{ name: "h2", department: "HR", is_head: 1 },
		])
		expect(r.head.name).toBe("h1")
		expect(r.members.map((m) => m.name)).toEqual(["h2"])
	})
})

describe("directoryDepartments", () => {
	it("groups non-HR by department, preserving order", () => {
		const r = directoryDepartments([
			{ name: "a", department: "HR" },
			{ name: "b", department: "IT" },
			{ name: "c", department: "Admin" },
			{ name: "d", department: "IT" },
		])
		expect(r.map((g) => g.department)).toEqual(["IT", "Admin"])
		expect(r[0].contacts.map((c) => c.name)).toEqual(["b", "d"])
	})
})

describe("upcomingHolidays", () => {
	const LIST = [
		{ holiday_date: "2026-11-01", description: "Past" },
		{ holiday_date: "2027-01-01", description: "New Year" },
		{ holiday_date: "2026-12-31", description: "Year End" },
		{ holiday_date: "2027-03-23", description: "Pakistan Day" },
	]

	it("returns only future-or-today holidays, sorted ascending", () => {
		const r = upcomingHolidays(LIST, "2026-12-29")
		expect(r.map((h) => h.description)).toEqual(["Year End", "New Year", "Pakistan Day"])
	})

	it("includes a holiday falling exactly today", () => {
		const r = upcomingHolidays(LIST, "2026-12-31")
		expect(r[0].description).toBe("Year End")
	})

	it("caps the count at max", () => {
		const r = upcomingHolidays(LIST, "2026-01-01", 2)
		expect(r.length).toBe(2)
		expect(r.map((h) => h.description)).toEqual(["Past", "Year End"])
	})

	it("formats a human label and keeps the raw date", () => {
		const r = upcomingHolidays([{ holiday_date: "2027-01-01", description: "New Year" }], "2026-12-29")
		expect(r[0].holiday_date).toBe("2027-01-01")
		expect(typeof r[0].label).toBe("string")
		expect(r[0].label.length).toBeGreaterThan(0)
	})

	it("tolerates empty/missing input", () => {
		expect(upcomingHolidays(null, "2026-12-29")).toEqual([])
		expect(upcomingHolidays([{ description: "no date" }], "2026-12-29")).toEqual([])
	})
})
