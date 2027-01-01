import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useSessionStore } from "@/stores/session"

// The balance map now tags each leave type with `eligible` / `eligible_from`
// (the service gate, applicable_after). A type the employee can't yet apply for
// (e.g. Annual before 182 days, Hajj/Maternity before 365) must still show its
// card, but locked — greyed, with an "Eligible from <date>" note and no progress
// bar — instead of looking like a balance they can use. Faryal's request, 2027-01-01.
const callSpy = vi.fn((url) => {
	if (url === "hrms.api.get_leave_balance_map")
		return Promise.resolve({
			"Casual Leave": { allocated_leaves: 7, balance_leaves: 7, eligible: true, eligible_from: null },
			"Annual Leave": { allocated_leaves: 9, balance_leaves: 9, eligible: false, eligible_from: "2027-02-05" },
		})
	return Promise.resolve([])
})
vi.mock("@/data/call", () => ({ call: (url, args) => callSpy(url, args) }))
vi.mock("@/dev/mountProbe", () => ({ mountProbe: vi.fn() }))
vi.mock("@/composables/useOpenOnNew", () => ({ useOpenOnNew: vi.fn() }))

import Leave from "@/views/Leave.vue"

async function render() {
	const w = mount(Leave, { global: { plugins: [createPinia()], stubs: { RouterLink: true, SideSheet: true } } })
	useSessionStore().employee = "CT-1"
	await flushPromises()
	return w
}

beforeEach(() => {
	setActivePinia(createPinia())
	callSpy.mockClear()
})

describe("Leave balances — eligibility (applicable_after)", () => {
	it("locks a type the employee isn't eligible for yet and shows when it unlocks", async () => {
		const w = await render()
		const cards = w.find('[data-testid="balance-cards"]')
		expect(cards.text()).toContain("Annual Leave")
		expect(cards.text()).toContain("Casual Leave")

		const locked = w.findAll('[data-testid="locked"]')
		expect(locked).toHaveLength(1) // only Annual is locked
		expect(locked[0].text()).toContain("Eligible from")
		expect(locked[0].text()).toContain("5 Feb 2027")
	})

	it("does not lock an eligible type (the eligible card carries no lock note)", async () => {
		const w = await render()
		const eligibleCard = w.findAll('[data-testid="balance-card"]').find((c) => c.text().includes("Casual Leave"))
		expect(eligibleCard).toBeTruthy()
		expect(eligibleCard.find('[data-testid="locked"]').exists()).toBe(false)
	})
})
