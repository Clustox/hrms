import { ref } from "vue"
import { mount } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"

const pendingRows = ref([
	{ id: "L1", doctype: "Leave Application", type: "Leave", employee_name: "Asad Ali", detail: "10 Dec · 1 day" },
	{ id: "P1", doctype: "Attendance Request", type: "Missed punch", employee_name: "Sana Tariq", detail: "Check-in · 11 Dec · 9:00 AM" },
])
const decidedRows = ref([
	{ id: "L9", doctype: "Leave Application", type: "Leave", employee_name: "Mehwish Khan", detail: "1 Dec", status: "Rejected" },
	{ id: "L8", doctype: "Leave Application", type: "Leave", employee_name: "Bilal Ahmed", detail: "2 Dec", status: "Approved" },
])

const decidedHasMore = ref(false)
const decidedLoadMore = vi.fn()
vi.mock("@/data/approvals", () => ({
	useApprovals: () => ({ rows: pendingRows, loading: ref(false), decide: vi.fn(), bulkDecide: vi.fn(), reload: vi.fn() }),
	useDecidedApprovals: () => ({
		rows: decidedRows,
		loading: ref(false),
		reload: vi.fn(),
		hasMore: decidedHasMore,
		loadingMore: ref(false),
		loadMore: decidedLoadMore,
	}),
}))

import Approvals from "@/views/Approvals.vue"

const RouterLinkStub = { props: ["to"], template: "<a><slot /></a>" }

function mountView() {
	return mount(Approvals, { global: { plugins: [createPinia()], stubs: { RouterLink: RouterLinkStub } } })
}

beforeEach(() => {
	setActivePinia(createPinia())
	decidedHasMore.value = false
	decidedLoadMore.mockClear()
})

describe("Approvals — pending vs decided history", () => {
	it("shows the actionable pending queue by default", () => {
		const w = mountView()
		expect(w.find('[data-testid="select-all"]').exists()).toBe(true) // bulk actions available
		expect(w.text()).toContain("Asad Ali")
		expect(w.text()).not.toContain("Mehwish Khan") // decided rows not shown yet
	})

	it("filters the pending queue to missed-punch requests", async () => {
		const w = mountView()
		expect(w.text()).toContain("Sana Tariq") // visible under "All"
		const tab = w.findAll("button").find((b) => b.text() === "Missed punch")
		expect(tab).toBeTruthy()
		await tab.trigger("click")
		expect(w.text()).toContain("Sana Tariq")
		expect(w.text()).not.toContain("Asad Ali") // leave row filtered out
	})

	it("switches to a read-only decided history with status pills", async () => {
		const w = mountView()
		await w.find('[data-testid="view-decided"]').trigger("click")

		expect(w.text()).toContain("Mehwish Khan")
		expect(w.text()).toContain("Approved")
		expect(w.text()).toContain("Rejected")
		// history is read-only: no select-all, no per-row checkbox, no bulk bar
		expect(w.find('[data-testid="select-all"]').exists()).toBe(false)
		expect(w.find('[data-testid="bulk-bar"]').exists()).toBe(false)
	})

	it("shows Load more only in the decided tab when more history is available, and paging fetches it", async () => {
		decidedHasMore.value = true
		const w = mountView()
		// pending tab: no decided pagination control
		expect(w.find('[data-testid="load-more"]').exists()).toBe(false)

		await w.find('[data-testid="view-decided"]').trigger("click")
		const btn = w.find('[data-testid="load-more"]')
		expect(btn.exists()).toBe(true)
		await btn.trigger("click")
		expect(decidedLoadMore).toHaveBeenCalled()
	})

	it("hides Load more in the decided tab when the history is fully loaded", async () => {
		decidedHasMore.value = false
		const w = mountView()
		await w.find('[data-testid="view-decided"]').trigger("click")
		expect(w.find('[data-testid="load-more"]').exists()).toBe(false)
	})
})
