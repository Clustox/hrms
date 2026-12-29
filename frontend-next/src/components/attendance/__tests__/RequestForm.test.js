import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
import { call } from "@/data/call"
import RequestForm from "@/components/attendance/RequestForm.vue"

const APPROVERS_METHOD = "hrms.hr.doctype.attendance_request.attendance_request.get_my_approvers"

function routeCall() {
	call.mockImplementation((method) => {
		if (method === APPROVERS_METHOD)
			return Promise.resolve({
				team_lead: "tl@x.com",
				team_lead_name: "Tariq Lead",
				manager: "mg@x.com",
				manager_name: "Mona Manager",
			})
		if (method === "frappe.client.insert") return Promise.resolve({ name: "AR-NEW" })
		return Promise.resolve(null)
	})
}

const mountForm = (props = {}) =>
	mount(RequestForm, { props: { employee: "E1", defaultReason: "Work From Home", ...props } })

beforeEach(() => {
	call.mockReset()
	routeCall()
})

async function setPick(w, testid, value) {
	w.findComponent(`[data-testid="${testid}"]`).vm.$emit("update:modelValue", value)
	await w.vm.$nextTick()
}

describe("RequestForm (WFH / On Duty)", () => {
	it("shows the team lead and manager who will approve", async () => {
		const w = mountForm()
		await flushPromises()
		expect(w.text()).toContain("Tariq Lead")
		expect(w.text()).toContain("Mona Manager")
	})

	it("defaults To date to the From date and previews total days", async () => {
		const w = mountForm()
		await flushPromises()
		await setPick(w, "req-from", "2026-12-07")
		await flushPromises()
		expect(w.findComponent(`[data-testid="req-to"]`).props("modelValue")).toBe("2026-12-07")
		await setPick(w, "req-to", "2026-12-09")
		await flushPromises()
		expect(w.find('[data-testid="req-total"]').text()).toContain("3")
	})

	it("blocks submit until a reason is given", async () => {
		const w = mountForm()
		await flushPromises()
		await setPick(w, "req-from", "2026-12-07")
		await flushPromises()
		expect(w.find('[data-testid="req-submit"]').attributes("disabled")).toBeDefined()
		await w.find('[data-testid="req-explanation"]').setValue("Plumber visit")
		await flushPromises()
		expect(w.find('[data-testid="req-submit"]').attributes("disabled")).toBeUndefined()
	})

	it("submits an Attendance Request with from_date, to_date and explanation", async () => {
		const w = mountForm()
		await flushPromises()
		await setPick(w, "req-from", "2026-12-07")
		await setPick(w, "req-to", "2026-12-08")
		await w.find('[data-testid="req-explanation"]').setValue("Plumber visit")
		await flushPromises()
		await w.find("form").trigger("submit.prevent")
		await flushPromises()
		const insert = call.mock.calls.find((c) => c[0] === "frappe.client.insert")
		expect(insert).toBeTruthy()
		const doc = insert[1].doc
		expect(doc.doctype).toBe("Attendance Request")
		expect(doc.reason).toBe("Work From Home")
		expect(doc.from_date).toBe("2026-12-07")
		expect(doc.to_date).toBe("2026-12-08")
		expect(doc.explanation).toBe("Plumber visit")
	})
})
