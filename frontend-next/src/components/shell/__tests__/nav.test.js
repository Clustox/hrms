import { describe, it, expect } from "vitest"
import { navGroups } from "@/components/shell/nav"

const group = (label) => navGroups.find((g) => g.label === label)
const labels = (label) => group(label).items.map((i) => i.label)

describe("navGroups", () => {
	it("People hub sits in Me, right after Home", () => {
		const me = labels("Me")
		expect(me.indexOf("People hub")).toBe(me.indexOf("Home") + 1)
	})
	it("People hub is not in the Team group", () => {
		expect(labels("Team")).not.toContain("People hub")
	})
})
