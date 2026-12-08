// Month grid for the Attendance calendar. Monday-first, padded to whole weeks.
// Dates are built from LOCAL components (never UTC-sliced) so a cell's date string
// equals the timesheet row's `attendance_date` exactly — no off-by-one.

const STATUS_MAP = {
	Present: "present",
	"Half Day": "present",
	Absent: "absent",
	"On Leave": "leave",
	"Work From Home": "wfh",
	"Checked In": "missing",
	"Missing Punch": "missing",
}

function localISO(y, m0, d) {
	return `${y}-${String(m0 + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`
}

export function buildMonthGrid(year, month0, { todayISO = "", holidays = [], rowsByDate = {} } = {}) {
	const holidaySet = new Set(holidays)
	const firstDow = (new Date(year, month0, 1).getDay() + 6) % 7 // Monday = 0
	const daysInMonth = new Date(year, month0 + 1, 0).getDate()

	const cells = []
	for (let i = 0; i < firstDow; i++) cells.push(null)

	for (let d = 1; d <= daysInMonth; d++) {
		const date = localISO(year, month0, d)
		const dow = new Date(year, month0, d).getDay() // 0 Sun … 6 Sat
		const isHoliday = holidaySet.has(date)
		const row = rowsByDate[date]
		let status = "none"
		if (isHoliday) status = "holiday"
		else if (row && STATUS_MAP[row.status]) status = STATUS_MAP[row.status]
		cells.push({
			date,
			dayNum: d,
			inMonth: true,
			isToday: date === todayISO,
			isWeekend: dow === 0 || dow === 6,
			isHoliday,
			status,
			hours: row ? Number(row.working_hours) || 0 : 0,
		})
	}

	while (cells.length % 7 !== 0) cells.push(null)

	const weeks = []
	for (let i = 0; i < cells.length; i += 7) weeks.push(cells.slice(i, i + 7))
	return weeks
}
