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

export function shiftProgress(elapsedSec, targetSec) {
	const target = targetSec || 1
	const pct = Math.max(0, Math.min(100, (Number(elapsedSec || 0) / target) * 100))
	const left = Math.max(0, target - Number(elapsedSec || 0))
	return { pct, remainingLabel: left > 0 ? `${fmtDuration(left)} to go` : "Target reached" }
}
