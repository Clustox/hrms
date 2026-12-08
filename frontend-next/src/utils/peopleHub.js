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
