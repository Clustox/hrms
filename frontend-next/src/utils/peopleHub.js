// Resolve a People Hub link (policy document, process related-link) into something
// the UI can render: an in-app router target for internal routes, or an external
// href for http(s) and file URLs. Process links are authored as app paths
// ("/leaves", "/hrms_next/leaves") so "Apply for leave" deep-links into the PWA;
// policy documents are "/private/files/..." which must open as a real browser nav.
export function resolveHubLink(url) {
	const s = (url || "").trim()
	if (!s) return null
	if (/^https?:\/\//i.test(s) || s.startsWith("/private/") || s.startsWith("/files/") || s.startsWith("/api/")) {
		return { external: true, href: s }
	}
	if (s.startsWith("/")) {
		// In-app route. Strip either app mount prefix (/hrms_next, or the legacy
		// /hrms that older content was authored against) so vue-router matches —
		// the makeover's routes mirror the old app's, so /hrms/leaves -> /leaves.
		const to = s.replace(/^\/hrms(_next)?(?=\/|$)/, "") || "/"
		return { external: false, to }
	}
	// A bare word like "leaves" -> treat as an app route too.
	return { external: false, to: "/" + s }
}

// Drop system / placeholder contacts (Administrator, Guest, test seed rows) so
// "Who to ask" shows real people. A published contact with a real person email is
// kept; obvious non-HR system accounts are filtered.
const SYSTEM_EMAILS = new Set(["admin@example.com", "administrator", "guest"])
export function realContacts(contacts) {
	return (contacts || []).filter((c) => {
		const email = (c.email || "").trim().toLowerCase()
		const name = (c.person_name || "").trim().toLowerCase()
		if (SYSTEM_EMAILS.has(email)) return false
		if (email === "admin" || email.startsWith("administrator@")) return false
		if (name === "administrator" || name === "guest" || /\btest\b/.test(name)) return false
		return true
	})
}

// The People & Culture org chart is the HR department. The head node is the HR
// contact flagged is_head (the first, if several); the rest render as the row
// below. Input is expected pre-sorted (get_hub returns sort_order asc).
export const TEAM_DEPARTMENT = "HR"
export function peopleTeam(contacts) {
	const hr = (contacts || []).filter((c) => c.department === TEAM_DEPARTMENT)
	const headIdx = hr.findIndex((c) => Boolean(c.is_head))
	const head = headIdx === -1 ? null : hr[headIdx]
	const members = hr.filter((_, i) => i !== headIdx)
	return { head, members }
}

// Upcoming public holidays for the People Hub: the next `max` holidays on or
// after `todayISO`, sorted ascending, each with a human label. Input is the raw
// `get_holidays_for_employee` payload (rows of { holiday_date, description });
// ISO "YYYY-MM-DD" strings sort correctly lexicographically.
export function upcomingHolidays(holidays, todayISO, max = 5) {
	return (holidays || [])
		.filter((h) => h.holiday_date && h.holiday_date >= todayISO)
		.sort((a, b) => (a.holiday_date < b.holiday_date ? -1 : a.holiday_date > b.holiday_date ? 1 : 0))
		.slice(0, max)
		.map((h) => ({
			holiday_date: h.holiday_date,
			description: h.description,
			label: new Date(h.holiday_date).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }),
		}))
}

// "Who to ask": every non-HR contact, grouped by department. Group order and
// within-group order follow first appearance in the (already sorted) input.
export function directoryDepartments(contacts) {
	const groups = []
	const byDept = new Map()
	for (const c of contacts || []) {
		if (c.department === TEAM_DEPARTMENT) continue
		let g = byDept.get(c.department)
		if (!g) {
			g = { department: c.department, contacts: [] }
			byDept.set(c.department, g)
			groups.push(g)
		}
		g.contacts.push(c)
	}
	return groups
}
