// Profile self-service data access. The save goes through the owner-only,
// field-restricted backend endpoint (hrms.api.save_profile_fields) — the
// employee is resolved server-side from the session, so no employee name is
// sent, and only self-service-safe fields are accepted.
import { call } from "@/data/call"

// Persist a subset of the employee's own editable fields. `values` is a map
// like { cell_number, personal_email, education: [...], ... }. Resolves to the
// backend result ({ ok, employee }) or throws an ApiError with a message.
export function saveProfileFields(values) {
	return call("hrms.api.save_profile_fields", { values })
}

// The display name of the employee's manager (reports_to is an Employee id).
export async function getReportsToName(employee) {
	if (!employee) return ""
	try {
		const res = await call("hrms.api.get_reports_to_employee_name", { employee })
		return res || ""
	} catch (e) {
		return ""
	}
}
