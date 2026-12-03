import { describe, it, expect } from "vitest"
import { resolveHubLink, realContacts } from "@/utils/peopleHub"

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
