<template>
	<form class="flex flex-col gap-4" @submit.prevent="submit">
		<p class="text-sm text-ink-soft">
			Request a missed check-in or check-out. Once your manager approves it, the punch is added to your attendance.
		</p>

		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Date</span>
			<input v-model="date" type="date" data-testid="punch-date" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>

		<div class="grid grid-cols-2 gap-3">
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">Punch</span>
				<select v-model="logType" data-testid="punch-log-type" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm">
					<option value="Check-in">Check-in</option>
					<option value="Check-out">Check-out</option>
				</select>
			</label>
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">Time</span>
				<input v-model="time" type="time" step="1" data-testid="punch-time" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
			</label>
		</div>

		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Reason</span>
			<textarea v-model="explanation" rows="3" data-testid="punch-reason" placeholder="Why was the punch missed?" class="p-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>

		<Button type="submit" variant="solid" data-testid="punch-submit" :disabled="!canSubmit">Request punch</Button>
	</form>
</template>

<script setup>
import { ref, computed } from "vue"
import { useSessionStore } from "@/stores/session"
import { call } from "@/data/call"
import { toastBus } from "@/data/toastBus"
import Button from "@/components/ui/Button.vue"

const emit = defineEmits(["submitted"])
const session = useSessionStore()

const date = ref("")
const logType = ref("Check-in")
const time = ref("")
const explanation = ref("")
const pending = ref(false)

const canSubmit = computed(() => !pending.value && date.value && logType.value && time.value && explanation.value.trim())

async function submit() {
	if (!canSubmit.value) return
	pending.value = true
	// normalize "HH:MM" to "HH:MM:SS" (custom_punch_time is a Time field)
	const t = /^\d{2}:\d{2}$/.test(time.value) ? `${time.value}:00` : time.value
	try {
		await call("frappe.client.insert", {
			doc: {
				doctype: "Attendance Request",
				employee: session.employee,
				company: session.company,
				from_date: date.value,
				to_date: date.value,
				custom_is_punch_request: 1,
				reason: "Missed Punch",
				custom_log_type: logType.value,
				custom_punch_time: t,
				explanation: explanation.value.trim(),
			},
		})
		toastBus.emit({ type: "success", message: "Punch request submitted" })
		emit("submitted")
	} catch (e) {
		toastBus.emit({ type: "error", message: (e && e.message) || "Couldn't submit the punch request" })
	} finally {
		pending.value = false
	}
}
</script>
