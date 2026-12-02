import { call } from "@/data/call"

// Module-level cache: get_doctype_fields is stable for a session, so fetch each
// doctype's meta at most once.
const cache = new Map()

export function useDoctypeFields() {
	async function load(doctype) {
		if (!cache.has(doctype)) {
			cache.set(doctype, await call("hrms.api.get_doctype_fields", { doctype }))
		}
		return cache.get(doctype)
	}
	return { load, cache }
}

// Per-doctype shaping for the CREATE form. `create` = the ordered fieldname
// allowlist (null = show every non-hidden/non-read-only meta field).
const CONFIG = {
	"Attendance Request": {
		create: ["from_date", "custom_log_type", "custom_punch_time", "explanation"],
		relabel: { from_date: "Date", explanation: "Reason" },
		reqd: ["custom_log_type", "custom_punch_time", "explanation"],
		defaults: { custom_is_punch_request: 1, reason: "Missed Punch" },
	},
}

export function fieldConfig(doctype) {
	const c = CONFIG[doctype] || {}
	return {
		create: c.create ?? null,
		relabel: c.relabel || {},
		reqd: c.reqd || [],
		defaults: c.defaults || {},
		order: c.create || [],
	}
}
