// Count working days in an inclusive date range, excluding weekends and the given
// public holidays (array of "YYYY-MM-DD"). Used for the leave summary ("N working days").
// Dates are compared by LOCAL calendar day to stay aligned with the holiday list.
function localISO(d) {
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
}

export function workingDaysBetween(from, to, holidays = []) {
	const holiday = new Set(holidays)
	const d = new Date(from + "T00:00:00")
	const end = new Date(to + "T00:00:00")
	let count = 0
	while (d <= end) {
		const dow = d.getDay() // 0 Sun … 6 Sat
		if (dow !== 0 && dow !== 6 && !holiday.has(localISO(d))) count++
		d.setDate(d.getDate() + 1)
	}
	return count
}
