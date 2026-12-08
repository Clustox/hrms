<template>
	<form class="flex flex-col gap-4" @submit.prevent="submit">
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Reason</span>
			<select v-model="reason" data-testid="req-reason" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm">
				<option>Work From Home</option>
				<option>On Duty</option>
			</select>
		</label>

		<div class="grid grid-cols-2 gap-3">
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">From</span>
				<input v-model="from" type="date" data-testid="req-from" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
			</label>
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">To</span>
				<input v-model="to" type="date" data-testid="req-to" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
			</label>
		</div>

		<div v-if="totalDays" class="rounded-card border border-line p-4 flex justify-between text-sm" data-testid="req-total">
			<span class="text-ink-soft">Total days</span><span class="font-semibold tnum">{{ totalDays }}</span>
		</div>

		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Reason <span class="text-warn-ink">*</span></span>
			<textarea v-model="explanation" data-testid="req-explanation" rows="4" placeholder="Shared with your approver" class="p-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>

		<!-- Who approves this: team lead then manager (read-only preview, the
		     same pairing the old WFH form showed). -->
		<ApproverNote :approvers="[{ label: 'Team lead', name: teamLeadName }, { label: 'Manager', name: managerName }]" />

		<Button type="submit" variant="solid" data-testid="req-submit" :disabled="!canSubmit">Submit request</Button>
	</form>
</template>

<script setup>
import { ref, computed, watch, onMounted } from "vue"
import { call } from "@/data/call"
import { wfhApprovers } from "@/data/approvers"
import { toastBus } from "@/data/toastBus"
import Button from "@/components/ui/Button.vue"
import ApproverNote from "@/components/doc/ApproverNote.vue"

const props = defineProps({
	employee: { type: String, default: "" },
	date: { type: String, default: "" },
	defaultReason: { type: String, default: "On Duty" },
})
const emit = defineEmits(["submitted"])

const reason = ref(props.defaultReason)
const from = ref(props.date || "")
const to = ref(props.date || "")
const explanation = ref("")
const pending = ref(false)

// To defaults to From until the employee widens the range (same as the leave form).
watch(from, (f) => { if (f && (!to.value || to.value < f)) to.value = f })

// Inclusive day count — the same preview the old form showed; the server
// recomputes it on submit regardless.
const totalDays = computed(() => {
	if (!from.value || !to.value || to.value < from.value) return 0
	return Math.round((new Date(to.value) - new Date(from.value)) / 86400000) + 1
})

// Show who will approve (team lead then manager) so the employee knows before submitting.
const teamLeadName = ref("")
const managerName = ref("")
onMounted(async () => {
	try {
		const a = await wfhApprovers()
		teamLeadName.value = a.team_lead_name || ""
		managerName.value = a.manager_name || ""
	} catch (e) {}
})

const canSubmit = computed(() => !pending.value && !!from.value && !!to.value && to.value >= from.value && !!explanation.value.trim())

async function submit() {
	if (!canSubmit.value) return
	pending.value = true
	try {
		await call("frappe.client.insert", {
			doc: {
				doctype: "Attendance Request",
				employee: props.employee,
				reason: reason.value,
				from_date: from.value,
				to_date: to.value,
				explanation: explanation.value.trim(),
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
