import { ref, computed } from "vue"
import { call } from "@/data/call"
import { toastBus } from "@/data/toastBus"

function frappeNow() {
	const d = new Date()
	const p = (n) => String(n).padStart(2, "0")
	return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

// Check-in state is derived from TODAY's timesheet row only, so a forgotten IN from a
// previous day never reads as "still checked in" (the 24h-stale bug). toggle() inserts
// the punch optimistically and offers Undo.
export function useCheckin({ timesheet, employee, todayISO }) {
	const optimistic = ref(null) // null = follow the server-derived state
	const pending = ref(false)

	const derivedCheckedIn = computed(() => {
		const rows = timesheet.data.value || []
		const t = rows.find((r) => r.attendance_date === todayISO.value)
		return !!(t && t.in_time && !t.out_time)
	})
	const isCheckedIn = computed(() => (optimistic.value === null ? derivedCheckedIn.value : optimistic.value))
	const nextAction = computed(() => (isCheckedIn.value ? "out" : "in"))

	async function toggle() {
		if (pending.value) return
		const goingIn = nextAction.value === "in"
		optimistic.value = goingIn // flip the card immediately
		pending.value = true
		let created
		try {
			created = await call("frappe.client.insert", {
				doc: { doctype: "Employee Checkin", employee: employee.value, log_type: goingIn ? "IN" : "OUT", time: frappeNow() },
			})
		} catch (e) {
			optimistic.value = null
			toastBus.emit({ type: "error", message: e?.message || "Couldn't record your punch" })
			pending.value = false
			return
		}
		pending.value = false
		toastBus.emit({
			type: "success",
			message: goingIn ? "Checked in" : "Checked out",
			onUndo: async () => {
				try {
					if (created && created.name) await call("frappe.client.delete", { doctype: "Employee Checkin", name: created.name })
				} catch (e) {}
				optimistic.value = null
			},
		})
	}

	return { isCheckedIn, nextAction, pending, toggle }
}
