import { workingDaysBetween } from "./workingDays"

// Working days in a leave range (excl weekends + holidays) and the balance left after.
// A single-day half-day counts 0.5. `over` flags when the request exceeds the balance.
export function leaveRequestSummary({ from, to, holidays = [], balance = 0, halfDay = false }) {
	if (!from || !to || to < from) return { workingDays: 0, balanceAfter: balance, over: false }
	let days = workingDaysBetween(from, to, holidays)
	if (halfDay && from === to) days = days ? 0.5 : 0
	return { workingDays: days, balanceAfter: balance - days, over: days > balance }
}
