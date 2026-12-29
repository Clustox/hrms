// Portal check-in gate (UI side). The server enforces the real rule in
// hrms.portal_checkin_guard.guard_portal_checkin; this just keeps the button
// from being shown as actionable when a punch would be rejected.
//
// `status` is the payload of hrms.portal_checkin_guard.portal_checkin_status:
//   { allowed: boolean, reason: "wfh-or-exempt" | "no-wfh" | "no-employee" }
// or null/undefined while the request is still in flight.

export function canCheckin(status) {
	return status?.allowed === true
}

export function checkinGateNote(status) {
	if (!status || status.allowed) return ""
	if (status.reason === "no-employee") {
		return "Your employee profile isn’t set up for check-in yet. Please contact HR."
	}
	return "App check-in is only available on days you have an approved work-from-home request. Your office attendance is recorded automatically by the biometric device."
}
