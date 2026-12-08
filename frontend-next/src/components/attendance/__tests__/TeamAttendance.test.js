import { ref } from "vue"
import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useSessionStore } from "@/stores/session"

// Capture each useResource instance by its url so we can inspect the fetch args.
const resources = {}
vi.mock("@/data/useResource", () => ({
	useResource: ({ url }) => {
		const r = { data: ref(null), loading: ref(false), fetch: vi.fn().mockResolvedValue(null), reload: vi.fn() }
		resources[url] = r
		return r
	},
}))

import TeamAttendance from "@/components/attendance/TeamAttendance.vue"

beforeEach(() => {
	setActivePinia(createPinia())
	for (const k of Object.keys(resources)) delete resources[k]
})

describe("TeamAttendance", () => {
	it("requests ALL direct reports in one page (not the default page_length=10)", async () => {
		const session = useSessionStore()
		session.isManager = true
		mount(TeamAttendance, { props: { fromDate: "2026-11-01", toDate: "2026-11-30" } })
		await flushPromises()

		const overview = resources["hrms.api.get_timesheet_overview"]
		expect(overview.fetch).toHaveBeenCalledTimes(1)
		const args = overview.fetch.mock.calls[0][0]
		expect(args.scope).toBe("subordinates")
		expect(args.page_length).toBeGreaterThanOrEqual(100)
	})

	it("does not fetch when the user is not a manager", async () => {
		const session = useSessionStore()
		session.isManager = false
		mount(TeamAttendance, { props: { fromDate: "2026-11-01", toDate: "2026-11-30" } })
		await flushPromises()

		const overview = resources["hrms.api.get_timesheet_overview"]
		expect(overview.fetch).not.toHaveBeenCalled()
	})
})
