import { mount, RouterLinkStub } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import StatCard from "@/components/ui/StatCard.vue"
import ProgressBar from "@/components/ui/ProgressBar.vue"
import WeekBars from "@/components/ui/WeekBars.vue"

const stubs = { RouterLink: RouterLinkStub }

describe("StatCard", () => {
	it("renders value/unit/tag and links to href", () => {
		const w = mount(StatCard, {
			props: { label: "Annual leave", value: 1, unit: "of 10 days left", tag: "Low", pct: "90%", foot: "9 used", href: "/leaves" },
			global: { stubs },
		})
		expect(w.text()).toContain("Annual leave")
		expect(w.text()).toContain("1")
		expect(w.text()).toContain("of 10 days left")
		expect(w.text()).toContain("Low")
		expect(w.findComponent(RouterLinkStub).props("to")).toBe("/leaves")
	})
})

describe("ProgressBar", () => {
	it("clamps pct to the 0..100 range", () => {
		const hi = mount(ProgressBar, { props: { pct: 150 } })
		expect(hi.find('[data-testid="bar-fill"]').attributes("style")).toContain("width: 100%")
		const lo = mount(ProgressBar, { props: { pct: -5 } })
		expect(lo.find('[data-testid="bar-fill"]').attributes("style")).toContain("width: 0%")
	})
})

describe("WeekBars", () => {
	it("flags a no-record day as hatched", () => {
		const days = [
			{ day: "Mon", val: "No record", heightPct: 100, hatched: true },
			{ day: "Tue", val: "9h 38m", heightPct: 96 },
		]
		const w = mount(WeekBars, { props: { days } })
		const bars = w.findAll('[data-testid="weekbar"]')
		expect(bars.length).toBe(2)
		expect(bars[0].attributes("data-hatched")).toBe("true")
		expect(bars[1].attributes("data-hatched")).toBe("false")
	})
})
