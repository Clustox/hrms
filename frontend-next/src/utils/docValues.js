// Convert field values between the control (what the UI binds) and the wire
// (what Frappe's set_value / insert expects). The old app leaned on frappe-ui
// to do this; we do it explicitly so the data-driven forms save correctly.

const NUMERIC = ["Float", "Int", "Currency"]
const EMPTY_TO_NULL = ["Link", "Date", "Datetime", "Time", "Select"]

export function coerceOut(field, value) {
	const t = field?.fieldtype
	if (t === "Check") return value ? 1 : 0
	if (NUMERIC.includes(t)) {
		if (value === "" || value === null || value === undefined) return null
		const n = Number(value)
		return Number.isNaN(n) ? null : n
	}
	if (EMPTY_TO_NULL.includes(t)) {
		return value === "" || value === undefined ? null : value
	}
	return value
}

export function coerceIn(field, value) {
	if (field?.fieldtype === "Check") return Boolean(value)
	return value
}
