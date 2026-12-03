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

// Shape a raw get_doctype_fields list for a create form: keep only cfg.create (if
// set), order by cfg.order, relabel, and mark reqd / read_only. Returns NEW field
// objects (never mutates the cached meta).
export function applyConfig(fields, cfg = {}) {
	const { create = null, relabel = {}, reqd = [], readOnly = [], order = [] } = cfg
	let out = (fields || []).map((f) => ({ ...f }))
	if (Array.isArray(create)) out = out.filter((f) => create.includes(f.fieldname))
	out.forEach((f) => {
		if (relabel[f.fieldname]) f.label = relabel[f.fieldname]
		if (reqd.includes(f.fieldname)) f.reqd = 1
		if (readOnly.includes(f.fieldname)) f.read_only = 1
	})
	if (order && order.length) out.sort((a, b) => {
		const ia = order.indexOf(a.fieldname)
		const ib = order.indexOf(b.fieldname)
		return (ia === -1 ? 999 : ia) - (ib === -1 ? 999 : ib)
	})
	return out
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
