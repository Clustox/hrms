// Team Reports data access (manager-only). One date-range overview call plus
// the CSV download endpoints ported from the old /hrms app.
import { call } from "@/data/call"

// The consolidated overview: attendance, leave usage, who's-off, expense
// summary and pending-approval aging for the caller's direct reports.
export function teamOverview(fromDate, toDate) {
	return call("hrms.team_reports.team_overview", { from_date: fromDate, to_date: toDate })
}

// Format a Date as YYYY-MM-DD from its LOCAL components. Never use
// Date.toISOString() for this: it serializes in UTC, so a local-midnight date in
// a positive-offset zone (e.g. UTC+5) becomes the previous day, drifting every
// report range a day earlier.
export function isoDate(d) {
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
}

// Build a CSV string from columns + rows, Excel-safe (quotes, BOM handled by caller).
export function toCsv(columns, rows) {
	const esc = (v) => {
		const s = v === null || v === undefined ? "" : String(v)
		return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
	}
	return [columns, ...rows].map((r) => r.map(esc).join(",")).join("\n")
}

// Trigger a client-side CSV download (BOM so Excel reads UTF-8).
export function downloadCsv(filename, csv) {
	if (typeof document === "undefined") return
	const blob = new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8;" })
	const url = URL.createObjectURL(blob)
	const a = document.createElement("a")
	a.href = url
	a.download = filename
	document.body.appendChild(a)
	a.click()
	a.remove()
	URL.revokeObjectURL(url)
}

// Hours / Leaves CSV for the team over a date range (hrms.team_reports.team_report).
// Returns { empty } so the caller can toast "nothing to download".
export async function downloadTeamReport(fromDate, toDate, kind) {
	const data = await call("hrms.team_reports.team_report", { from_date: fromDate, to_date: toDate, kind })
	if (!data || data.empty || !data.rows || !data.rows.length) return { empty: true }
	downloadCsv(`team-${kind}-${fromDate}_to_${toDate}.csv`, toCsv(data.columns, data.rows))
	return { empty: false }
}

// Export the team's approved leaves for a month (hrms.api.get_team_leaves_for_export).
export async function downloadTeamLeaves(month) {
	const rows = await call("hrms.api.get_team_leaves_for_export", { month })
	if (!rows || !rows.length) return { empty: true }
	const cols = ["Employee", "Leave Type", "From", "To", "Days", "Reason"]
	const body = rows.map((r) => [
		r.employee_name, r.leave_type, r.from_date, r.to_date, r.total_leave_days, r.description || "",
	])
	downloadCsv(`team-approved-leaves-${month}.csv`, toCsv(cols, body))
	return { empty: false }
}
