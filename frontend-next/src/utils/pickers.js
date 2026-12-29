// Pure date/time helpers behind the custom DatePicker and TimePicker. No locale, no
// `new Date(string)` parsing (Safari-safe — components only), so the same value renders
// identically on every device. Time is kept as a 24-hour "HH:MM" string (what the backend
// Time field and Frappe expect); the 12h + AM/PM split lives only in the picker UI.

const WD = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

export function pad2(n) {
	return String(n).padStart(2, "0")
}

// "YYYY-MM-DD" -> { y, m (1-12), d } or null
export function parseYMD(s) {
	const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || ""))
	return m ? { y: +m[1], m: +m[2], d: +m[3] } : null
}

export function ymd(y, m, d) {
	return `${y}-${pad2(m)}-${pad2(d)}`
}

// "Wed, 16 Dec 2026"
export function fmtDateDisplay(s) {
	const p = parseYMD(s)
	if (!p) return ""
	const dow = new Date(p.y, p.m - 1, p.d).getDay()
	return `${WD[dow]}, ${p.d} ${MON[p.m - 1]} ${p.y}`
}

// Full 6x7 Monday-first grid for a month (month 1-12). Each cell { y, m, d, inMonth }.
export function monthGrid(year, month) {
	const first = new Date(year, month - 1, 1)
	const startDow = (first.getDay() + 6) % 7 // Monday = 0
	const start = new Date(year, month - 1, 1 - startDow)
	const weeks = []
	for (let w = 0; w < 6; w++) {
		const row = []
		for (let i = 0; i < 7; i++) {
			const cur = new Date(start)
			cur.setDate(start.getDate() + w * 7 + i)
			row.push({ y: cur.getFullYear(), m: cur.getMonth() + 1, d: cur.getDate(), inMonth: cur.getMonth() === month - 1 })
		}
		weeks.push(row)
	}
	return weeks
}

export function addMonths(year, month, delta) {
	const idx = year * 12 + (month - 1) + delta
	return { year: Math.floor(idx / 12), month: (idx % 12) + 1 }
}

export function monthLabel(year, month) {
	return `${MON[month - 1]} ${year}`
}

// "HH:MM[:SS]" (24h) -> { hour12, minute, ampm } or null
export function from24h(s) {
	const m = /^(\d{1,2}):(\d{2})(?::\d{2})?$/.exec(String(s || ""))
	if (!m) return null
	const h = +m[1]
	const min = +m[2]
	if (h > 23 || min > 59) return null
	return { hour12: h % 12 || 12, minute: min, ampm: h < 12 ? "AM" : "PM" }
}

// (1-12, 0-59, "AM"|"PM") -> "HH:MM" (24h) or null
export function to24h(hour12, minute, ampm) {
	const h12 = +hour12
	const min = +minute
	if (!(h12 >= 1 && h12 <= 12) || !(min >= 0 && min <= 59)) return null
	let h = h12 % 12
	if (ampm === "PM") h += 12
	return `${pad2(h)}:${pad2(min)}`
}

// "HH:MM" (24h) -> "12:20 AM"
export function fmtTimeDisplay(s) {
	const t = from24h(s)
	return t ? `${t.hour12}:${pad2(t.minute)} ${t.ampm}` : ""
}
