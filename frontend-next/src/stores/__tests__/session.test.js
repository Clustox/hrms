import { setActivePinia, createPinia } from "pinia"
import { describe, it, expect, beforeEach, vi } from "vitest"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
import { call } from "@/data/call"
import { useSessionStore } from "@/stores/session"

beforeEach(() => {
	setActivePinia(createPinia())
	vi.clearAllMocks()
})

describe("session store", () => {
	it("boot with no Employee sets employee=null + isManager=false and does not throw", async () => {
		call.mockResolvedValueOnce({}) // get_current_employee_info -> {}
		const s = useSessionStore()

		await expect(s.boot()).resolves.toBeDefined()

		expect(s.employee).toBeNull()
		expect(s.isManager).toBe(false)
		// has_subordinates must NOT be called when there is no employee
		expect(call).toHaveBeenCalledTimes(1)
	})
})
