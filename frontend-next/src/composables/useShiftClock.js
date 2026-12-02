import { ref, computed, onMounted, onBeforeUnmount, getCurrentInstance } from "vue"
import { fmtDuration, parseFrappeDateTime } from "@/utils/time"

// Live "time since check-in" for the Home shift card. `checkin` is an object exposing a
// `.time` (Frappe datetime string) or null. With no check-in the clock reads 0:00:00.
export function useShiftClock(checkin) {
	const now = ref(Date.now())

	const startMs = computed(() => {
		const t = checkin && checkin.time
		if (!t) return null
		const d = parseFrappeDateTime(t)
		return d ? d.getTime() : null
	})
	const checkedIn = computed(() => startMs.value != null)
	const elapsed = computed(() => (startMs.value == null ? 0 : Math.max(0, Math.floor((now.value - startMs.value) / 1000))))
	const clock = computed(() => fmtDuration(elapsed.value, true))
	const shortTime = computed(() => fmtDuration(elapsed.value, false))

	if (getCurrentInstance()) {
		let iv
		onMounted(() => {
			iv = setInterval(() => {
				now.value = Date.now()
			}, 1000)
		})
		onBeforeUnmount(() => clearInterval(iv))
	}

	return { checkedIn, elapsed, clock, shortTime }
}
