import { ref } from "vue"
import { setActivePinia, createPinia } from "pinia"
import { describe, it, expect, vi, beforeEach } from "vitest"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
vi.mock("@/data/toastBus", () => ({ toastBus: { emit: vi.fn() } }))
vi.mock("@/data/useResource", () => ({
	useResource: () => ({ data: ref([]), loading: ref(false), reload: vi.fn() }),
}))

import { call } from "@/data/call"
import { toastBus } from "@/data/toastBus"
import { useApprovals } from "@/data/approvals"

beforeEach(() => {
	setActivePinia(createPinia())
	vi.clearAllMocks()
})

describe("useApprovals.bulkDecide — surfaces the failure reason (M-1)", () => {
	it("includes the per-item reason, deduped, when some items fail", async () => {
		call.mockResolvedValueOnce({
			done: ["L1"],
			failed: [
				{ name: "W1", error: "The employee is already on approved leave that day, so this can't be approved." },
				{ name: "W2", error: "The employee is already on approved leave that day, so this can't be approved." },
			],
		})
		const { bulkDecide } = useApprovals()
		await bulkDecide([{ id: "L1", doctype: "Leave Application" }, { id: "W1", doctype: "Attendance Request" }, { id: "W2", doctype: "Attendance Request" }], "approve")

		const toast = toastBus.emit.mock.calls.at(-1)[0]
		expect(toast.type).toBe("info")
		expect(toast.message).toContain("1 approved")
		expect(toast.message).toContain("2 skipped")
		// the reason appears once, not twice
		expect(toast.message).toContain("already on approved leave")
		expect(toast.message.match(/already on approved leave/g)).toHaveLength(1)
	})

	it("when nothing succeeds, leads with the reason as an error toast", async () => {
		call.mockResolvedValueOnce({ done: [], failed: [{ name: "W1", error: "That day is a holiday, so there's no attendance to record." }] })
		const { bulkDecide } = useApprovals()
		await bulkDecide([{ id: "W1", doctype: "Attendance Request" }], "approve")

		const toast = toastBus.emit.mock.calls.at(-1)[0]
		expect(toast.type).toBe("error")
		expect(toast.message).toContain("That day is a holiday")
	})

	it("plain success when all go through", async () => {
		call.mockResolvedValueOnce({ done: ["L1", "L2"], failed: [] })
		const { bulkDecide } = useApprovals()
		await bulkDecide([{ id: "L1", doctype: "Leave Application" }, { id: "L2", doctype: "Leave Application" }], "reject")

		const toast = toastBus.emit.mock.calls.at(-1)[0]
		expect(toast.type).toBe("success")
		expect(toast.message).toBe("2 rejected")
	})
})
