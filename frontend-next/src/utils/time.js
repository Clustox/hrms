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

export function shiftProgress(elapsedSec, targetSec) {
	const target = targetSec || 1
	const pct = Math.max(0, Math.min(100, (Number(elapsedSec || 0) / target) * 100))
	const left = Math.max(0, target - Number(elapsedSec || 0))
	return { pct, remainingLabel: left > 0 ? `${fmtDuration(left)} to go` : "Target reached" }
}
