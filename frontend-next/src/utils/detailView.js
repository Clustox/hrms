// Curated read-only presentation for a request/claim detail page. The raw
// get_doctype_fields meta is a full Desk field set (naming series, posting date,
// letter head, currency/exchange rate, taxes…) which is noise for an employee and
// clashes with the clean create forms. detailView() shapes a doc + its meta into a
// small ordered set of key/value rows plus any child-table item lists, mirroring
// the create-form allowlist philosophy (see useDoctypeFields.applyConfig).

// Per-doctype allowlist: `summary` is the ordered fieldname set shown as key/value
// rows; `tables` describes child tables to render as item lists; `relabel` renames
// a field for display.
const CONFIG = {
	"Leave Application": {
		summary: ["leave_type", "from_date", "to_date", "half_day", "half_day_date", "total_leave_days", "description", "leave_approver"],
		relabel: { description: "Reason", leave_approver: "Approver", total_leave_days: "Days" },
	},
	"Attendance Request": {
		summary: ["from_date", "to_date", "reason", "custom_log_type", "custom_punch_time", "half_day", "explanation"],
		relabel: { custom_log_type: "Punch type", custom_punch_time: "Punch time", explanation: "Reason" },
	},
	"Expense Claim": {
		summary: ["posting_date", "expense_approver", "total_claimed_amount", "total_sanctioned_amount", "approval_status", "remark"],
		relabel: {
			posting_date: "Date", expense_approver: "Approver",
			total_claimed_amount: "Claimed", total_sanctioned_amount: "Sanctioned",
		},
		tables: [{
			fieldname: "expenses", label: "Expense items",
			columns: [
				{ fieldname: "expense_type", label: "Type" },
				{ fieldname: "expense_date", label: "Date" },
				{ fieldname: "description", label: "Description" },
				{ fieldname: "amount", label: "Amount" },
				{ fieldname: "sanctioned_amount", label: "Sanctioned" },
			],
		}],
	},
}

// The curated field allowlist for a doctype (null = no curation configured), used
// to shape the owner-edit form the same way the read-only view is shaped.
export function detailSummaryFields(doctype) {
	return CONFIG[doctype]?.summary || null
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

function isEmpty(v) {
	return v === null || v === undefined || v === "" || (Array.isArray(v) && v.length === 0)
}

// Format a YYYY-MM-DD (optionally with time) as "d MMM yyyy", without timezone drift.
function formatDate(value) {
	const m = String(value).match(/^(\d{4})-(\d{2})-(\d{2})/)
	if (!m) return String(value)
	const [, y, mo, d] = m
	return `${Number(d)} ${MONTHS[Number(mo) - 1]} ${y}`
}

function formatNumber(value) {
	const n = Number(value)
	if (Number.isNaN(n)) return String(value)
	return n.toLocaleString("en-US", { maximumFractionDigits: 2 })
}

// Display string for a value given its field meta (or a column heuristic for child
// cells, where full meta isn't available).
export function formatValue(field, value) {
	if (isEmpty(value)) return ""
	const t = field?.fieldtype
	const name = field?.fieldname || ""
	if (t === "Check") return value ? "Yes" : "No"
	if (t === "Date" || t === "Datetime" || /(^|_)date$/.test(name)) return formatDate(value)
	if (t === "Currency" || t === "Float" || t === "Int" || /amount|sanctioned|claimed|total/.test(name)) return formatNumber(value)
	return String(value)
}

// Shape (doctype, meta fields, doc) -> { rows, tables } for the curated detail view.
export function detailView(doctype, fields, doc) {
	const cfg = CONFIG[doctype] || {}
	const metaByName = Object.fromEntries((fields || []).map((f) => [f.fieldname, f]))
	const relabel = cfg.relabel || {}

	const rows = []
	for (const fieldname of cfg.summary || []) {
		const meta = metaByName[fieldname]
		if (!meta) continue
		const raw = doc?.[fieldname]
		if (isEmpty(raw)) continue
		rows.push({
			fieldname,
			label: relabel[fieldname] || meta.label || fieldname,
			value: formatValue(meta, raw),
			raw,
		})
	}

	const tables = []
	for (const tcfg of cfg.tables || []) {
		const data = doc?.[tcfg.fieldname]
		if (!Array.isArray(data) || data.length === 0) continue
		// Only keep columns at least one row actually fills, so an all-empty
		// column (e.g. no sanctioned amounts yet) doesn't render a dead column.
		const columns = tcfg.columns.filter((c) => data.some((r) => !isEmpty(r[c.fieldname])))
		tables.push({
			fieldname: tcfg.fieldname,
			label: tcfg.label,
			columns,
			rows: data.map((r) => {
				const out = {}
				for (const c of columns) out[c.fieldname] = formatValue({ fieldname: c.fieldname }, r[c.fieldname])
				return out
			}),
		})
	}

	return { rows, tables }
}
