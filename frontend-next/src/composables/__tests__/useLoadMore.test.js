import { describe, it, expect, vi } from "vitest"
import { ref, nextTick } from "vue"
import { useLoadMore } from "@/composables/useLoadMore"

describe("useLoadMore", () => {
	it("starts at the given page size", () => {
		const { limit } = useLoadMore(vi.fn(), () => [], 20)
		expect(limit.value).toBe(20)
	})

	it("hasMore is true only while the loaded list fills the current limit", () => {
		// getList returns a reactive .value (as the views do: allLeaves.value etc.),
		// so the computed re-tracks when the list changes.
		const list = ref(new Array(20).fill(0))
		const { hasMore, limit } = useLoadMore(vi.fn(), () => list.value, 20)
		expect(hasMore.value).toBe(true) // 20 loaded == limit 20 → maybe more
		list.value = new Array(15).fill(0)
		expect(hasMore.value).toBe(false) // fewer than the limit → no more
		limit.value = 10
		list.value = new Array(12).fill(0)
		expect(hasMore.value).toBe(true)
	})

	it("hasMore tolerates a null/undefined list", () => {
		const { hasMore } = useLoadMore(vi.fn(), () => null, 20)
		expect(hasMore.value).toBe(false)
	})

	it("loadMore grows the limit by the page size and calls load", async () => {
		const load = vi.fn().mockResolvedValue(undefined)
		const { limit, loadMore } = useLoadMore(load, () => [], 50)
		await loadMore()
		expect(limit.value).toBe(100)
		expect(load).toHaveBeenCalledTimes(1)
	})

	it("loadMore ignores re-entrant clicks while a load is in flight", async () => {
		let resolve
		const load = vi.fn(() => new Promise((r) => (resolve = r)))
		const { limit, loadMore, loadingMore } = useLoadMore(load, () => [], 20)
		const first = loadMore()
		await nextTick()
		expect(loadingMore.value).toBe(true)
		await loadMore() // second click while first is pending — ignored
		expect(load).toHaveBeenCalledTimes(1)
		expect(limit.value).toBe(40)
		resolve()
		await first
		expect(loadingMore.value).toBe(false)
	})

	it("reset returns the limit to the page size", () => {
		const { limit, reset } = useLoadMore(vi.fn(), () => [], 20)
		limit.value = 80
		reset()
		expect(limit.value).toBe(20)
	})
})
