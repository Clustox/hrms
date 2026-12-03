// Resolve who will approve a request, so the employee sees it before submitting.
import { call } from "@/data/call"

export async function leaveApprover(employee) {
	if (!employee) return { name: "", approverName: "", mandatory: false, options: [] }
	const d = (await call("hrms.api.get_leave_approval_details", { employee })) || {}
	const options = (d.department_approvers || []).map((a) => ({
		value: a.name,
		label: a.full_name || a.name,
	}))
	return {
		name: d.leave_approver || "",
		approverName: d.leave_approver_name || "",
		mandatory: !!d.is_mandatory,
		options,
	}
}

// WFH / Attendance Request: team lead then manager (the live preview the old
// "Request Attendance" form used before the doc exists).
export async function wfhApprovers() {
	return (await call("hrms.hr.doctype.attendance_request.attendance_request.get_my_approvers", {})) || {}
}
