import { ref, computed } from "vue"
import { call } from "@/data/call"
import { toastBus } from "@/data/toastBus"
import { parseFrappeDateTime } from "@/utils/time"

// A single open punch (IN with no OUT) older than this is treated as a forgotten
// check-in, not an active session — no real shift runs this long. Below it, an open
// punch from last night still counts, so people working past midnight can check out.
const OPEN_CHECKIN_MAX_HOURS = 18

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

// Check-in state is derived from the most recent OPEN punch (an IN with no matching OUT)
// within OPEN_CHECKIN_MAX_HOURS. Looking only at today's row broke overnight workers: past
// midnight their open punch lives on yesterday's row, so they saw "Check in" and couldn't
// clock out. The time window still guards the 24h-stale bug — a punch older than a plausible
// shift reads as a forgotten IN, not an active session. On toggle the optimistic state ALSO
// carries the check-in time, so the shift clock starts ticking immediately via `clockSource`
// — without waiting for a timesheet refetch.
export function useCheckin({ timesheet, employee, todayISO, reload }) {
	const optimistic = ref(null) // null = follow server; true = in; false = out
	const optimisticTime = ref(null) // Frappe datetime of the optimistic check-in
	const pending = ref(false)

	// Confirm-before-record: clicking Check in/out opens a prompt (promptOpen) that
	// shows the time; only confirm() actually records. This replaces the old
	// fire-on-click + optimistic flip, which could leave someone believing they'd
	// punched when the request had quietly failed. On failure the prompt STAYS open
	// with a visible error so a missed punch can't go unnoticed.
	const promptOpen = ref(false)
	const promptAction = ref(null) // "in" | "out"
	const error = ref("")
	const submitting = ref(false)

	const derivedCheckin = computed(() => {
		const rows = timesheet.data.value || []
		// Newest open punch across the fetched rows — may be yesterday's for someone who
		// clocked in before midnight and is still on the clock. in_time is "YYYY-MM-DD HH:MM:SS",
		// which sorts chronologically as a string.
		const open = rows
			.filter((r) => r.in_time && !r.out_time)
			.sort((a, b) => (a.in_time < b.in_time ? 1 : -1))[0]
		if (!open) return null
		const inAt = parseFrappeDateTime(open.in_time)
		if (!inAt) return null
		if (Date.now() - inAt.getTime() > OPEN_CHECKIN_MAX_HOURS * 3600 * 1000) return null
		return open.in_time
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

	// Open the confirmation prompt for the current action. Records nothing yet.
	function requestToggle() {
		if (pending.value) return
		promptAction.value = nextAction.value
		error.value = ""
		promptOpen.value = true
	}

	function cancel() {
		if (submitting.value) return
		promptOpen.value = false
		error.value = ""
		promptAction.value = null
	}

	// Record the punch the user just confirmed. The TIME IS STAMPED BY THE SERVER
	// (Employee Checkin.time defaults to "Now"); we deliberately send NO client clock,
	// which was the root of the wrong-time reports (a skewed device clock stored a
	// wrong punch time verbatim). On success close the prompt and reflect the
	// server-recorded time; on failure keep the prompt open with the error.
	async function confirm() {
		if (submitting.value) return
		const goingIn = promptAction.value === "in"
		submitting.value = true
		pending.value = true
		error.value = ""
		const pos = await getPosition()
		let created
		try {
			created = await call("frappe.client.insert", {
				doc: {
					doctype: "Employee Checkin",
					employee: employee.value,
					log_type: goingIn ? "IN" : "OUT",
					latitude: pos ? pos.latitude : undefined,
					longitude: pos ? pos.longitude : undefined,
				},
			})
		} catch (e) {
			error.value = (e && e.message) || "Couldn't record your punch — please try again."
			submitting.value = false
			pending.value = false
			return // prompt stays open; the failure is visible, never silent
		}
		// Reflect the SERVER-recorded time so the shift clock starts from the truth.
		optimistic.value = goingIn
		optimisticTime.value = goingIn ? created && created.time : null
		submitting.value = false
		pending.value = false
		promptOpen.value = false
		promptAction.value = null
		toastBus.emit({ type: "success", message: goingIn ? "Checked in" : "Checked out" })
		if (typeof reload === "function") reload()
	}

	return { isCheckedIn, nextAction, pending, requestToggle, confirm, cancel, promptOpen, promptAction, error, submitting, clockSource, currentTime }
}
