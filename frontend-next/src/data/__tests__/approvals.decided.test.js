import { flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"

// useDecidedApprovals pages by growing a single limit and refetching from the
// start (useLoadMore). Stub call() to return up to `available` rows capped at the
// requested `limit`, so the "load more" heuristic is driven without a backend.
let available = 0
const callSpy = vi.fn((url, args) => {
	if (url === "hrms.api.get_decided_approvals") {
		const n = Math.min(available, args.limit)
		return Promise.resolve(
			Array.from({ length: n }, (_, i) => ({ id: `D-${i}`, doctype: "Leave Application", type: "Leave", status: "Approved" }))
		)
	}
	return Promise.resolve([])
})
vi.mock("@/data/call", () => ({ call: (url, args) => callSpy(url, args) }))

import { useDecidedApprovals } from "@/data/approvals"

beforeEach(() => {
	callSpy.mockClear()
	available = 0
})

describe("useDecidedApprovals — pagination", () => {
	it("fetches the first page at limit 50 and hides load-more when it isn't full", async () => {
		available = 10
		const d = useDecidedApprovals()
		await flushPromises()
		expect(callSpy).toHaveBeenCalledWith("hrms.api.get_decided_approvals", { limit: 50 })
		expect(d.rows.value.length).toBe(10)
		expect(d.hasMore.value).toBe(false)
	})

	it("grows the limit on loadMore and keeps load-more visible while the page fills", async () => {
		available = 120
		const d = useDecidedApprovals()
		await flushPromises()
		expect(d.rows.value.length).toBe(50)
		expect(d.hasMore.value).toBe(true)

		await d.loadMore()
		await flushPromises()
		expect(callSpy).toHaveBeenLastCalledWith("hrms.api.get_decided_approvals", { limit: 100 })
		expect(d.rows.value.length).toBe(100)
		expect(d.hasMore.value).toBe(true)
	})

	it("hides load-more once a page comes back short", async () => {
		available = 60
		const d = useDecidedApprovals()
		await flushPromises()
		await d.loadMore()
		await flushPromises()
		expect(d.rows.value.length).toBe(60)
		expect(d.hasMore.value).toBe(false)
	})
})
