// Resolve who will approve a request, so the employee sees it before submitting.
import { call } from "@/data/call"

// Leave and Expense share the same approval-details shape: a default approver,
// its display name, the selectable department list, and whether it's mandatory.
async function approvalDetails(method, employee, approverField) {
	if (!employee) return { name: "", approverName: "", mandatory: false, options: [] }
	const d = (await call(method, { employee })) || {}
	const options = (d.department_approvers || []).map((a) => ({
		value: a.name,
		label: a.full_name || a.name,
	}))
	return {
		name: d[approverField] || "",
		approverName: d[`${approverField}_name`] || "",
		mandatory: !!d.is_mandatory,
		options,
	}
}

export function leaveApprover(employee) {
	return approvalDetails("hrms.api.get_leave_approval_details", employee, "leave_approver")
}

export function expenseApprover(employee) {
	return approvalDetails("hrms.api.get_expense_approval_details", employee, "expense_approver")
}

// WFH / Attendance Request: team lead then manager (the live preview the old
// "Request Attendance" form used before the doc exists).
export async function wfhApprovers() {
	return (await call("hrms.hr.doctype.attendance_request.attendance_request.get_my_approvers", {})) || {}
}
