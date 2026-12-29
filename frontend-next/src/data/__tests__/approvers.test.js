import { describe, it, expect, vi, beforeEach } from "vitest"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
import { call } from "@/data/call"
import { leaveApprover, expenseApprover, wfhApprovers } from "@/data/approvers"

beforeEach(() => call.mockReset())

describe("approvers", () => {
	it("leaveApprover resolves the default + the selectable department list", async () => {
		call.mockResolvedValue({
			leave_approver: "mgr@x.com",
			leave_approver_name: "Manager Mo",
			is_mandatory: 1,
			department_approvers: [
				{ name: "mgr@x.com", full_name: "Manager Mo" },
				{ name: "hr@x.com", full_name: "HR Hana" },
			],
		})
		const a = await leaveApprover("E1")
		expect(call).toHaveBeenCalledWith("hrms.api.get_leave_approval_details", { employee: "E1" })
		expect(a.name).toBe("mgr@x.com")
		expect(a.approverName).toBe("Manager Mo")
		expect(a.mandatory).toBe(true)
		expect(a.options).toEqual([
			{ value: "mgr@x.com", label: "Manager Mo" },
			{ value: "hr@x.com", label: "HR Hana" },
		])
	})

	it("expenseApprover resolves the default + the selectable department list", async () => {
		call.mockResolvedValue({
			expense_approver: "fin@x.com",
			expense_approver_name: "Finance Fay",
			is_mandatory: 0,
			department_approvers: [{ name: "fin@x.com", full_name: "Finance Fay" }],
		})
		const a = await expenseApprover("E1")
		expect(call).toHaveBeenCalledWith("hrms.api.get_expense_approval_details", { employee: "E1" })
		expect(a.name).toBe("fin@x.com")
		expect(a.approverName).toBe("Finance Fay")
		expect(a.mandatory).toBe(false)
		expect(a.options).toEqual([{ value: "fin@x.com", label: "Finance Fay" }])
	})

	it("wfhApprovers returns team lead + manager via get_my_approvers", async () => {
		call.mockResolvedValue({ team_lead: "TL", team_lead_name: "Team Lead", manager: "MG", manager_name: "The Manager" })
		const a = await wfhApprovers()
		expect(call).toHaveBeenCalledWith("hrms.hr.doctype.attendance_request.attendance_request.get_my_approvers", {})
		expect(a.team_lead_name).toBe("Team Lead")
		expect(a.manager_name).toBe("The Manager")
	})
})
