import { fmtDuration, parseFrappeDateTime } from "@/utils/time"

const WORKED = ["Present", "Checked In", "Missing Punch", "Half Day", "Work From Home"]

export function attendanceSummary(rows, workingDays) {
	const list = rows || []
	const present = list.filter((r) => WORKED.includes(r.status)).length
	const absent = list.filter((r) => r.status === "Absent").length
	const leave = list.filter((r) => r.status === "On Leave").length
	const worked = list.filter((r) => (Number(r.working_hours) || 0) > 0)
	const totalHours = worked.reduce((a, r) => a + (Number(r.working_hours) || 0), 0)
	return {
		present,
		absent,
		leave,
		avgHours: worked.length ? totalHours / worked.length : 0,
		pct: workingDays ? Math.round((present / workingDays) * 100) : 0,
	}
}

// A past weekday (Mon–Fri) this week with no attendance record and no approved
// reason to be off is a "missed punch" the employee should fix. A public holiday,
// an approved-leave day, a WFH/Half-Day, or any day with a check-in is NOT a
// missed punch. Returns the first such day's short label (e.g. "Mon 30") or null.
// `now` (Date) and `todayISO` are injected so the result is deterministic to test.
const COVERED = ["Present", "Checked In", "Missing Punch", "Half Day", "Work From Home", "On Leave"]

function isoOf(d) {
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
}

// The Monday (00:00) of the week containing `now`. Its ISO can be in the previous
// month, which is why Home widens its attendance fetch to cover it.
export function weekStart(now) {
	const m = new Date(now)
	m.setHours(0, 0, 0, 0)
	m.setDate(m.getDate() - ((m.getDay() + 6) % 7)) // 0 = Monday
	return m
}

export function missedPunchDay(rows, holidayDates, now, todayISO) {
	const holidays = new Set(holidayDates || [])
	const byDate = Object.fromEntries((rows || []).map((r) => [r.attendance_date, r]))
	const monday = weekStart(now)
	for (let i = 0; i < 5; i++) {
		const d = new Date(monday)
		d.setDate(monday.getDate() + i)
		const key = isoOf(d)
		if (key >= todayISO) continue // today or later — not yet missed
		if (holidays.has(key)) continue // a holiday is not a missed punch
		const r = byDate[key]
		const covered = r && (r.in_time || COVERED.includes(r.status))
		if (!covered) return d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric" })
	}
	return null
}

function cell(v) {
	const s = String(v ?? "")
	return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s
}

function timeOf(t) {
	const d = parseFrappeDateTime(t)
	return d ? d.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }) : ""
}

export function timesheetCsv(rows) {
	const header = ["Date", "Check-in", "Check-out", "Hours", "Status"]
	const lines = [header.map(cell).join(",")]
	for (const r of rows || []) {
		lines.push(
			[r.attendance_date, timeOf(r.in_time), timeOf(r.out_time), fmtDuration((Number(r.working_hours) || 0) * 3600), r.status || ""]
				.map(cell)
				.join(",")
		)
	}
	return "﻿" + lines.join("\r\n")
}

// Position in/out on an 8:00 → 24:00 (16h) bar as 0–100%, relative to the day the
// check-in belongs to. Clamped so an overnight/early punch can't overflow the bar.
export function dayTimeline(row) {
	const anchor = row && (row.in_time || row.out_time) ? parseFrappeDateTime(row.in_time || row.out_time) : null
	if (!anchor) return { hasIn: false, hasOut: false, inPct: 0, outPct: 0 }
	const dayStart = new Date(anchor.getFullYear(), anchor.getMonth(), anchor.getDate(), 8, 0, 0).getTime()
	const span = 16 * 3600 * 1000
	const pct = (t) => {
		const d = parseFrappeDateTime(t)
		return d ? Math.max(0, Math.min(100, ((d.getTime() - dayStart) / span) * 100)) : 0
	}
	return {
		hasIn: !!(row && row.in_time),
		hasOut: !!(row && row.out_time),
		inPct: row && row.in_time ? pct(row.in_time) : 0,
		outPct: row && row.out_time ? pct(row.out_time) : 0,
	}
}

// A check-in's geolocation arrives as a raw JSON blob
// (`{"verified":false,"latitude":31.58,"longitude":74.29}`) which must never
// render verbatim in the UI. Collapse it to a friendly label; pass a plain place
// name through unchanged; hide anything unparseable.
export function formatLocation(value) {
	if (value === null || value === undefined || value === "") return ""
	let obj = value
	if (typeof value === "string") {
		const s = value.trim()
		if (s[0] !== "{" && s[0] !== "[") return s // a plain place name — show as-is
		try {
			obj = JSON.parse(s)
		} catch {
			return "" // unparseable device blob — hide it
		}
	}
	if (obj && typeof obj === "object") {
		const hasCoords = obj.latitude != null || obj.longitude != null
		if (hasCoords || "verified" in obj) return obj.verified ? "Location verified" : "Location unverified"
		return ""
	}
	return ""
}
