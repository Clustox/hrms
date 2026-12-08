import { ref, nextTick } from "vue"
import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useSessionStore } from "@/stores/session"

// Capture each useResource instance by its url so we can inspect fetch args and
// feed a fake { total, rows } envelope back for pager assertions.
const resources = {}
vi.mock("@/data/useResource", () => ({
	useResource: ({ url }) => {
		const r = { data: ref(null), loading: ref(false), fetch: vi.fn().mockResolvedValue(null), reload: vi.fn() }
		resources[url] = r
		return r
	},
}))

import TeamAttendance from "@/components/attendance/TeamAttendance.vue"

const OV = "hrms.api.get_timesheet_overview"
const overview = () => resources[OV]
const lastArgs = () => overview().fetch.mock.calls.at(-1)[0]

function mountManager() {
	useSessionStore().isManager = true
	return mount(TeamAttendance, { props: { fromDate: "2026-11-01", toDate: "2026-11-30" } })
}

beforeEach(() => {
	setActivePinia(createPinia())
	for (const k of Object.keys(resources)) delete resources[k]
})
afterEach(() => vi.useRealTimers())

describe("TeamAttendance", () => {
	it("fetches the first page only (page_length 10, start 0) — not the whole team", async () => {
		mountManager()
		await flushPromises()
		expect(lastArgs()).toMatchObject({ scope: "subordinates", start: 0, page_length: 10 })
		expect(lastArgs().search).toBeUndefined()
	})

	it("does not fetch when the user is not a manager", async () => {
		useSessionStore().isManager = false
		mount(TeamAttendance, { props: { fromDate: "2026-11-01", toDate: "2026-11-30" } })
		await flushPromises()
		expect(overview().fetch).not.toHaveBeenCalled()
	})

	it("Next / Previous page through the team by shifting start", async () => {
		const w = mountManager()
		await flushPromises()
		overview().data.value = { total: 26, start: 0, page_length: 10, rows: [{ employee: "E1", employee_name: "A" }] }
		await nextTick()

		expect(w.find('[data-testid="team-pager"]').exists()).toBe(true)
		expect(w.find('[data-testid="team-prev"]').attributes("disabled")).toBeDefined() // disabled on page 1

		await w.find('[data-testid="team-next"]').trigger("click")
		await flushPromises()
		expect(lastArgs()).toMatchObject({ start: 10, page_length: 10 })

		await w.find('[data-testid="team-prev"]').trigger("click")
		await flushPromises()
		expect(lastArgs()).toMatchObject({ start: 0 })
	})

	it("search is sent server-side (debounced) and resets to the first page", async () => {
		vi.useFakeTimers()
		const w = mountManager()
		await flushPromises()
		// move off page 1 first
		overview().data.value = { total: 26, start: 0, page_length: 10, rows: [] }
		await nextTick()
		await w.find('[data-testid="team-next"]').trigger("click")
		await flushPromises()
		expect(lastArgs()).toMatchObject({ start: 10 })

		await w.find('[data-testid="team-search"]').setValue("ayesha")
		vi.advanceTimersByTime(300)
		await flushPromises()
		expect(lastArgs()).toMatchObject({ start: 0, search: "ayesha" })
	})

	it("no pager when the team fits on one page", async () => {
		const w = mountManager()
		await flushPromises()
		overview().data.value = { total: 7, start: 0, page_length: 10, rows: [{ employee: "E1", employee_name: "A" }] }
		await nextTick()
		expect(w.find('[data-testid="team-pager"]').exists()).toBe(false)
	})
})
