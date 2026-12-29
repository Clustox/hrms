import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
import { call } from "@/data/call"
vi.mock("@/data/files", () => ({ attachFileToDoc: vi.fn(() => Promise.resolve({ name: "FILE-1" })) }))
import { attachFileToDoc } from "@/data/files"
import ExpenseRequestForm from "@/components/expense/ExpenseRequestForm.vue"

function routeCall() {
	call.mockImplementation((method) => {
		if (method === "hrms.api.get_expense_approval_details")
			return Promise.resolve({
				expense_approver: "fin@x.com",
				expense_approver_name: "Finance Fay",
				is_mandatory: 0,
				department_approvers: [
					{ name: "fin@x.com", full_name: "Finance Fay" },
					{ name: "boss@x.com", full_name: "Big Boss" },
				],
			})
		if (method === "frappe.client.insert") return Promise.resolve({ name: "EXP-NEW" })
		return Promise.resolve(null)
	})
}

const mountForm = () =>
	mount(ExpenseRequestForm, {
		props: { employee: "E1", company: "Clustox", expenseTypes: [{ name: "Travel" }, { name: "Training" }] },
	})

async function attachFile(w, file) {
	const input = w.find('[data-testid="exp-attachment"]')
	Object.defineProperty(input.element, "files", { value: [file], configurable: true })
	await input.trigger("change")
	await flushPromises()
}

beforeEach(() => {
	call.mockReset()
	attachFileToDoc.mockClear()
	routeCall()
})

async function setPick(w, testid, value) {
	w.findComponent(`[data-testid="${testid}"]`).vm.$emit("update:modelValue", value)
	await w.vm.$nextTick()
}

describe("ExpenseRequestForm", () => {
	it("defaults to the first type once types arrive from the parent", async () => {
		const w = mount(ExpenseRequestForm, {
			props: { employee: "E1", company: "Clustox", expenseTypes: [] },
		})
		await flushPromises()
		await w.setProps({ expenseTypes: [{ name: "Travel" }, { name: "Training" }] })
		await flushPromises()
		expect(w.find('[data-testid="exp-type"]').element.value).toBe("Travel")
	})

	it("shows who will approve the claim", async () => {
		const w = mountForm()
		await flushPromises()
		expect(w.text()).toContain("Finance Fay")
	})

	it("submits an Expense Claim with the line item and chosen approver", async () => {
		const w = mountForm()
		await flushPromises()
		await w.find('[data-testid="exp-type"]').setValue("Training")
		await w.find('[data-testid="exp-purpose"]').setValue("Vue course")
		await w.find('[data-testid="exp-amount"]').setValue("1200")
		await setPick(w, "exp-date", "2026-12-02")
		await w.find('[data-testid="exp-approver"]').setValue("boss@x.com")
		await flushPromises()
		await w.find("form").trigger("submit.prevent")
		await flushPromises()
		const insert = call.mock.calls.find((c) => c[0] === "frappe.client.insert")
		expect(insert).toBeTruthy()
		const doc = insert[1].doc
		expect(doc.doctype).toBe("Expense Claim")
		expect(doc.expense_approver).toBe("boss@x.com")
		expect(doc.expenses[0].expense_type).toBe("Training")
		expect(doc.expenses[0].amount).toBe(1200)
	})

	it("blocks submit when an expense approver is mandatory but none is available", async () => {
		call.mockImplementation((method) => {
			if (method === "hrms.api.get_expense_approval_details")
				return Promise.resolve({ expense_approver: "", expense_approver_name: "", is_mandatory: 1, department_approvers: [] })
			if (method === "frappe.client.insert") return Promise.resolve({ name: "EXP-NEW" })
			return Promise.resolve(null)
		})
		const w = mountForm()
		await flushPromises()
		await w.find('[data-testid="exp-amount"]').setValue("500")
		await setPick(w, "exp-date", "2026-12-02")
		await flushPromises()
		expect(w.find('[data-testid="exp-submit"]').attributes("disabled")).toBeDefined()
	})

	it("still finalizes (no duplicate) when the receipt upload fails", async () => {
		attachFileToDoc.mockRejectedValueOnce(new Error("mime rejected"))
		const w = mountForm()
		await flushPromises()
		await w.find('[data-testid="exp-amount"]').setValue("500")
		await setPick(w, "exp-date", "2026-12-02")
		await attachFile(w, new File(["r"], "receipt.pdf", { type: "application/pdf" }))
		await w.find("form").trigger("submit.prevent")
		await flushPromises()
		const inserts = call.mock.calls.filter((c) => c[0] === "frappe.client.insert")
		expect(inserts).toHaveLength(1)
		expect(w.emitted("submitted")).toBeTruthy()
	})

	it("uploads the receipt against the new claim after insert", async () => {
		const w = mountForm()
		await flushPromises()
		await w.find('[data-testid="exp-type"]').setValue("Travel")
		await w.find('[data-testid="exp-amount"]').setValue("500")
		await setPick(w, "exp-date", "2026-12-02")
		await attachFile(w, new File(["r"], "receipt.pdf", { type: "application/pdf" }))
		await w.find("form").trigger("submit.prevent")
		await flushPromises()
		expect(attachFileToDoc).toHaveBeenCalledWith(expect.any(File), {
			doctype: "Expense Claim",
			name: "EXP-NEW",
		})
	})
})
