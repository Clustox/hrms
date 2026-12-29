import { mount } from "@vue/test-utils"
import { describe, it, expect } from "vitest"
import FilterTabs from "@/components/ui/FilterTabs.vue"

const options = [
	{ key: "all", label: "All", count: 4 },
	{ key: "pending", label: "Pending", count: 1 },
	{ key: "approved", label: "Approved", count: 2 },
]

describe("FilterTabs", () => {
	it("renders a tab per option with its count", () => {
		const w = mount(FilterTabs, { props: { modelValue: "all", options } })
		expect(w.find('[data-testid="filter-all"]').text()).toContain("All")
		expect(w.find('[data-testid="filter-all"]').text()).toContain("4")
		expect(w.find('[data-testid="filter-approved"]').text()).toContain("2")
	})

	it("marks the active tab as pressed", () => {
		const w = mount(FilterTabs, { props: { modelValue: "approved", options } })
		expect(w.find('[data-testid="filter-approved"]').attributes("aria-pressed")).toBe("true")
		expect(w.find('[data-testid="filter-all"]').attributes("aria-pressed")).toBe("false")
	})

	it("emits the chosen tab key on click", async () => {
		const w = mount(FilterTabs, { props: { modelValue: "all", options } })
		await w.find('[data-testid="filter-pending"]').trigger("click")
		expect(w.emitted("update:modelValue")[0]).toEqual(["pending"])
	})
})
