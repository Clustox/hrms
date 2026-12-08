import { ref } from "vue"
import { describe, it, expect, vi, beforeEach } from "vitest"

const route = { query: {} }
const router = { replace: vi.fn() }
vi.mock("vue-router", () => ({ useRoute: () => route, useRouter: () => router }))

// Call the onMounted callback synchronously so we can test without a component.
vi.mock("vue", async (orig) => {
	const actual = await orig()
	return { ...actual, onMounted: (cb) => cb() }
})

import { useOpenOnNew } from "@/composables/useOpenOnNew"

beforeEach(() => {
	route.query = {}
	router.replace.mockReset()
})

describe("useOpenOnNew", () => {
	it("opens the sheet and clears ?new when present", () => {
		route.query = { new: "1" }
		const open = ref(false)
		useOpenOnNew(open)
		expect(open.value).toBe(true)
		expect(router.replace).toHaveBeenCalledWith({ query: {} })
	})

	it("does nothing without ?new", () => {
		route.query = { status: "pending" }
		const open = ref(false)
		useOpenOnNew(open)
		expect(open.value).toBe(false)
		expect(router.replace).not.toHaveBeenCalled()
	})

	it("preserves other query params when stripping ?new", () => {
		route.query = { new: "1", tab: "approved" }
		useOpenOnNew(ref(false))
		expect(router.replace).toHaveBeenCalledWith({ query: { tab: "approved" } })
	})
})
