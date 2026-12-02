<template>
	<form class="flex flex-col gap-4" @submit.prevent="submit">
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Reason</span>
			<select v-model="reason" data-testid="req-reason" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm">
				<option>Missed Punch</option>
				<option>Work From Home</option>
				<option>On Duty</option>
			</select>
		</label>
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Date</span>
			<input v-model="date" type="date" data-testid="req-date" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Explanation</span>
			<textarea v-model="explanation" data-testid="req-explanation" rows="4" class="p-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>
		<Button type="submit" variant="solid" data-testid="req-submit" :disabled="pending || !date">Submit request</Button>
	</form>
</template>

<script setup>
import { ref } from "vue"
import { call } from "@/data/call"
import { toastBus } from "@/data/toastBus"
import Button from "@/components/ui/Button.vue"

const props = defineProps({
	employee: { type: String, default: "" },
	date: { type: String, default: "" },
	defaultReason: { type: String, default: "Missed Punch" },
})
const emit = defineEmits(["submitted"])

const reason = ref(props.defaultReason)
const date = ref(props.date || "")
const explanation = ref("")
const pending = ref(false)

async function submit() {
	if (pending.value || !date.value) return
	pending.value = true
	try {
		await call("frappe.client.insert", {
			doc: {
				doctype: "Attendance Request",
				employee: props.employee,
				reason: reason.value,
				from_date: date.value,
				to_date: date.value,
				explanation: explanation.value,
			},
		})
		toastBus.emit({ type: "success", message: "Request submitted" })
		emit("submitted")
	} catch (e) {
		toastBus.emit({ type: "error", message: (e && e.message) || "Couldn't submit the request" })
	} finally {
		pending.value = false
	}
}
</script>
