// A single status vocabulary across Leave Application, Attendance Request and
// Expense Claim, which each spell their statuses differently. We fold them into
// four buckets the list filters share.

export const STATUS_TABS = [
	{ key: "all", label: "All" },
	{ key: "pending", label: "Pending" },
	{ key: "approved", label: "Approved" },
	{ key: "rejected", label: "Rejected" },
]

export function normalizeStatus(status) {
	const v = String(status || "").trim().toLowerCase()
	if (v === "approved" || v === "paid") return "approved"
	if (v === "rejected") return "rejected"
	if (v === "cancelled" || v === "canceled") return "cancelled"
	// open, pending, draft, submitted, unknown and empty all read as "pending"
	return "pending"
}

export function matchesStatus(filterKey, status) {
	if (!filterKey || filterKey === "all") return true
	return normalizeStatus(status) === filterKey
}

// Tally rows into each tab bucket; `all` is the total. `getStatus` reads the
// status off a row (doctypes keep it under different field names).
export function countByStatus(rows, getStatus) {
	const counts = { all: 0, pending: 0, approved: 0, rejected: 0, cancelled: 0 }
	for (const row of rows || []) {
		counts.all += 1
		counts[normalizeStatus(getStatus(row))] += 1
	}
	return counts
}
