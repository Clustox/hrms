// Duration formatting for the whole app. "9h 38m" for summaries, "9:38:12" for the
// live shift clock. Always guards against null/NaN (no "NaNh NaNm" ever reaches a user).
export function fmtDuration(sec, withSeconds = false) {
	const s = Math.max(0, Math.floor(Number(sec) || 0))
	const h = Math.floor(s / 3600)
	const m = Math.floor((s % 3600) / 60)
	const ss = s % 60
	const pad = (n) => String(n).padStart(2, "0")
	return withSeconds ? `${h}:${pad(m)}:${pad(ss)}` : `${h}h ${pad(m)}m`
}

// Parse Frappe's "YYYY-MM-DD HH:MM:SS" (space, no zone) by components. `new Date(str)`
// on that form is implementation-defined and returns Invalid Date on iOS Safari — the
// PWA's primary target — so never hand that string straight to the Date constructor.
export function parseFrappeDateTime(s) {
	if (!s) return null
	// Only the SPACE-separated, zoneless form is parsed by components (local time) — that's
	// the one Safari mis-parses. A real ISO string (with "T" and/or a zone) is handled
	// correctly by the native Date constructor everywhere, so defer to it.
	const m = String(s).match(/^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})(?::(\d{2}))?$/)
	if (!m) {
		const d = new Date(s)
		return Number.isNaN(d.getTime()) ? null : d
	}
	return new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0))
}

const _WD = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
const _MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

// Human-readable preview of a missed-punch request: "Check-out · Wed 16 Dec · 12:20 AM".
// `date` is "YYYY-MM-DD"; `time` is the 24-hour "HH:MM" or "HH:MM:SS" that <input type="time">
// returns. Returns "" until both are present or if either is out of range. The point is to
// surface AM/PM explicitly as the user picks a time, so the 12-hour midnight trap (entering a
// just-after-midnight overnight check-out — 12:20 AM — as 12:20 PM) is caught before submit.
// Built from fixed weekday/month arrays and component parsing (no locale, Safari-safe).
export function punchPreview(date, time, logType) {
	const dm = String(date || "").match(/^(\d{4})-(\d{2})-(\d{2})$/)
	const tm = String(time || "").match(/^(\d{1,2}):(\d{2})(?::\d{2})?$/)
	if (!dm || !tm) return ""
	const h = +tm[1]
	const min = tm[2]
	if (h > 23 || +min > 59) return ""
	const d = new Date(+dm[1], +dm[2] - 1, +dm[3])
	if (Number.isNaN(d.getTime())) return ""
	const ap = h < 12 ? "AM" : "PM"
	const h12 = h % 12 || 12
	const when = `${_WD[d.getDay()]} ${+dm[3]} ${_MON[+dm[2] - 1]} · ${h12}:${min} ${ap}`
	return logType ? `${logType} · ${when}` : when
}

export function shiftProgress(elapsedSec, targetSec) {
	const target = targetSec || 1
	const pct = Math.max(0, Math.min(100, (Number(elapsedSec || 0) / target) * 100))
	const left = Math.max(0, target - Number(elapsedSec || 0))
	return { pct, remainingLabel: left > 0 ? `${fmtDuration(left)} to go` : "Target reached" }
}
