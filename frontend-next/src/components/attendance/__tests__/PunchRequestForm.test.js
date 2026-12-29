import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useSessionStore } from "@/stores/session"

vi.mock("@/data/call", () => ({ call: vi.fn().mockResolvedValue({ name: "AR-1" }) }))
import { call } from "@/data/call"
import PunchRequestForm from "@/components/attendance/PunchRequestForm.vue"

beforeEach(() => {
	setActivePinia(createPinia())
	const s = useSessionStore()
	s.employee = "CT-1"
	s.company = "Clustox"
	call.mockClear()
})

async function setPick(w, testid, value) {
	w.findComponent(`[data-testid="${testid}"]`).vm.$emit("update:modelValue", value)
	await w.vm.$nextTick()
}

describe("PunchRequestForm (fix a punch)", () => {
	it("submits an Attendance Request punch with log type + time", async () => {
		const w = mount(PunchRequestForm)
		await setPick(w, "punch-date", "2026-12-02")
		await w.find('[data-testid="punch-log-type"]').setValue("Check-out")
		await setPick(w, "punch-time", "23:00:00")
		await w.find('[data-testid="punch-reason"]').setValue("Forgot to check out")
		await w.find("form").trigger("submit.prevent")
		await flushPromises()

		expect(call).toHaveBeenCalledWith("frappe.client.insert", expect.objectContaining({ doc: expect.any(Object) }))
		const doc = call.mock.calls[0][1].doc
		expect(doc.doctype).toBe("Attendance Request")
		expect(doc.custom_is_punch_request).toBe(1)
		// the backend custom_log_type Select accepts "Check-in"/"Check-out" (mapped to IN/OUT
		// server-side); sending "IN"/"OUT" is rejected with "Punch Type cannot be IN".
		expect(doc.custom_log_type).toBe("Check-out")
		expect(doc.reason).toBe("Missed Punch")
		expect(doc.from_date).toBe("2026-12-02")
		expect(doc.to_date).toBe("2026-12-02")
		expect(doc.employee).toBe("CT-1")
	})

	it("shows a live AM/PM preview so a midnight check-out isn't entered as noon", async () => {
		const w = mount(PunchRequestForm)
		expect(w.find('[data-testid="punch-preview"]').exists()).toBe(false)
		await setPick(w, "punch-date", "2026-12-16")
		await w.find('[data-testid="punch-log-type"]').setValue("Check-out")
		await setPick(w, "punch-time", "00:20:09")
		expect(w.find('[data-testid="punch-preview"]').text()).toContain("12:20 AM")
		expect(w.find('[data-testid="punch-preview"]').text()).toContain("Check-out")
	})
})
