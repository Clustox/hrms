import { ref, computed, onMounted, onBeforeUnmount, getCurrentInstance } from "vue"
import { fmtDuration } from "@/utils/time"

// Live "time since check-in" for the Home shift card. `checkin` is the last IN log
// ({ time }) or null. With no check-in the clock reads 0:00:00 (never NaN).
export function useShiftClock(checkin) {
	const now = ref(Date.now())

	const checkedIn = computed(() => !!(checkin && checkin.time))
	const elapsed = computed(() => {
		if (!checkedIn.value) return 0
		const start = new Date(checkin.time).getTime()
		if (!Number.isFinite(start)) return 0
		return Math.max(0, Math.floor((now.value - start) / 1000))
	})
	const clock = computed(() => fmtDuration(elapsed.value, true))
	const shortTime = computed(() => fmtDuration(elapsed.value, false))

	// Only tick inside a real component (keeps the composable usable in plain unit tests).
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
