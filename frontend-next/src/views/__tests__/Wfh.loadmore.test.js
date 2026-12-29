import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useSessionStore } from "@/stores/session"

// The view fetches through useResource -> call(); stub call() to return up to
// `available` rows capped at the requested limit_page_length, so we can drive the
// "Load more" heuristic deterministically without a backend.
let available = 0
const callSpy = vi.fn((url, args) => {
	if (args?.doctype === "Attendance Request") {
		const n = Math.min(available, args.limit_page_length)
		return Promise.resolve(Array.from({ length: n }, (_, i) => ({ name: `AR-${i}`, from_date: "2026-01-01", to_date: "2026-01-01", status: "Pending", explanation: "x" })))
	}
	return Promise.resolve([])
})
vi.mock("@/data/call", () => ({ call: (url, args) => callSpy(url, args) }))
vi.mock("@/dev/mountProbe", () => ({ mountProbe: vi.fn() }))
vi.mock("@/composables/useOpenOnNew", () => ({ useOpenOnNew: vi.fn() }))

import Wfh from "@/views/Wfh.vue"

async function render() {
	const w = mount(Wfh, { global: { plugins: [createPinia()], stubs: { RouterLink: true } } })
	// session.employee drives the watch(immediate) load
	useSessionStore().employee = "CT-1"
	await flushPromises()
	return w
}

beforeEach(() => {
	setActivePinia(createPinia())
	callSpy.mockClear()
	available = 0
})

describe("Wfh — Load more", () => {
	it("hides the button when the first page isn't full", async () => {
		available = 10 // fewer than the initial 50
		const w = await render()
		expect(w.findAll('[data-testid="wfh-item"]').length).toBe(10)
		expect(w.find('[data-testid="load-more"]').exists()).toBe(false)
	})

	it("shows the button when the page is full, and clicking it fetches the next page", async () => {
		available = 120
		const w = await render()
		// initial fetch filled the 50-row limit → button visible
		expect(w.findAll('[data-testid="wfh-item"]').length).toBe(50)
		const btn = w.find('[data-testid="load-more"]')
		expect(btn.exists()).toBe(true)

		await btn.trigger("click")
		await flushPromises()

		// re-fetched with a grown limit and rendered the next page
		const lastArgs = callSpy.mock.calls.at(-1)[1]
		expect(lastArgs.limit_page_length).toBe(100)
		expect(w.findAll('[data-testid="wfh-item"]').length).toBe(100)
		expect(w.find('[data-testid="load-more"]').exists()).toBe(true) // 100 == limit, still maybe more
	})

	it("hides the button once a page comes back short", async () => {
		available = 60
		const w = await render()
		expect(w.find('[data-testid="load-more"]').exists()).toBe(true) // 50 == limit
		await w.find('[data-testid="load-more"]').trigger("click")
		await flushPromises()
		expect(w.findAll('[data-testid="wfh-item"]').length).toBe(60) // 60 < 100
		expect(w.find('[data-testid="load-more"]').exists()).toBe(false)
	})
})
