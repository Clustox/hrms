// Pure helpers for the Profile page: sensitive-value masking and a
// profile-completeness score. Kept framework-free so they're unit-testable.

// Mask all but the last `visible` characters of an account/IBAN-like string,
// grouping the dots for readability: "144323459491" -> "•••• 9491".
// Empty/non-string -> "".
export function maskAccount(value, visible = 4) {
	const s = value === null || value === undefined ? "" : String(value).trim()
	if (!s) return ""
	if (s.length <= visible) return s
	return "•••• " + s.slice(-visible)
}

// The fields that count toward a "complete" profile. Each is a predicate so
// child tables (arrays) and scalars are handled uniformly.
const COMPLETENESS_SIGNALS = [
	(e) => e.date_of_birth,
	(e) => e.gender,
	(e) => e.personal_email,
	(e) => e.cell_number,
	(e) => e.marital_status,
	(e) => e.current_address,
	(e) => e.person_to_be_contacted,
	(e) => e.emergency_phone_number,
	(e) => e.bank_name,
	(e) => Array.isArray(e.education) && e.education.length > 0,
	(e) => Array.isArray(e.external_work_history) && e.external_work_history.length > 0,
]

const filled = (v) => v !== null && v !== undefined && v !== "" && v !== false && v !== 0

// Percentage (0–100, integer) of completeness signals that are populated.
export function profileCompleteness(employee) {
	const e = employee || {}
	const total = COMPLETENESS_SIGNALS.length
	const done = COMPLETENESS_SIGNALS.reduce((n, sig) => n + (filled(sig(e)) ? 1 : 0), 0)
	return Math.round((done / total) * 100)
}

// Whole years between a joining date (YYYY-MM-DD) and now, for the tenure chip.
// Returns null when the date is missing/unparseable.
export function tenureYears(dateOfJoining, now = new Date()) {
	if (!dateOfJoining) return null
	const d = new Date(dateOfJoining)
	if (isNaN(d.getTime())) return null
	let years = now.getFullYear() - d.getFullYear()
	const m = now.getMonth() - d.getMonth()
	if (m < 0 || (m === 0 && now.getDate() < d.getDate())) years--
	return years < 0 ? null : years
}
