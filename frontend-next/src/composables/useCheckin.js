import { ref, computed } from "vue"
import { call } from "@/data/call"
import { toastBus } from "@/data/toastBus"

function frappeNow() {
	const d = new Date()
	const p = (n) => String(n).padStart(2, "0")
	return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
}

// HR Settings may require lat/long on every check-in (geolocation tracking). Best-effort
// capture; if it's unavailable the backend returns a clear message we surface.
function getPosition() {
	return new Promise((resolve) => {
		if (typeof navigator === "undefined" || !navigator.geolocation) return resolve(null)
		navigator.geolocation.getCurrentPosition(
			(p) => resolve({ latitude: p.coords.latitude, longitude: p.coords.longitude }),
			() => resolve(null),
			{ timeout: 8000, maximumAge: 60000 }
		)
	})
}

// Check-in state is derived from TODAY's timesheet row only, so a forgotten IN from a
// previous day never reads as "still checked in" (the 24h-stale bug). On toggle the
// optimistic state ALSO carries the check-in time, so the shift clock starts ticking
// immediately via `clockSource` — without waiting for a timesheet refetch.
export function useCheckin({ timesheet, employee, todayISO, reload }) {
	const optimistic = ref(null) // null = follow server; true = in; false = out
	const optimisticTime = ref(null) // Frappe datetime of the optimistic check-in
	const pending = ref(false)

	const derivedCheckin = computed(() => {
		const rows = timesheet.data.value || []
		const t = rows.find((r) => r.attendance_date === todayISO.value)
		return t && t.in_time && !t.out_time ? t.in_time : null
	})
	const currentTime = computed(() => {
		if (optimistic.value === null) return derivedCheckin.value
		return optimistic.value ? optimisticTime.value : null
	})
	const isCheckedIn = computed(() => currentTime.value != null)
	const nextAction = computed(() => (isCheckedIn.value ? "out" : "in"))

	// Stable object the shift clock reads each tick (getter keeps it reactive).
	const clockSource = {
		get time() {
			return currentTime.value
		},
	}

	async function toggle() {
		if (pending.value) return
		const goingIn = nextAction.value === "in"
		const stamp = frappeNow()
		optimistic.value = goingIn
		optimisticTime.value = goingIn ? stamp : null
		pending.value = true
		const pos = await getPosition()
		let created
		try {
			created = await call("frappe.client.insert", {
				doc: {
					doctype: "Employee Checkin",
					employee: employee.value,
					log_type: goingIn ? "IN" : "OUT",
					time: stamp,
					latitude: pos ? pos.latitude : undefined,
					longitude: pos ? pos.longitude : undefined,
				},
			})
		} catch (e) {
			optimistic.value = null
			optimisticTime.value = null
			toastBus.emit({ type: "error", message: (e && e.message) || "Couldn't record your punch" })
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
				optimisticTime.value = null
				if (typeof reload === "function") reload()
			},
		})
		if (typeof reload === "function") reload()
	}

	return { isCheckedIn, nextAction, pending, toggle, clockSource, currentTime }
}
