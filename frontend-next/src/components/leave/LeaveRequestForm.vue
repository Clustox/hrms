<template>
	<form class="flex flex-col gap-4" @submit.prevent="submit">
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Leave type</span>
			<select v-model="leaveType" data-testid="leave-type" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm">
				<option v-for="(b, type) in balanceMap" :key="type" :value="type">{{ type }} — {{ b.balance_leaves }} left</option>
			</select>
		</label>

		<div class="grid grid-cols-2 gap-3">
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">From</span>
				<input v-model="from" type="date" data-testid="leave-from" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
			</label>
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">To</span>
				<input v-model="to" type="date" data-testid="leave-to" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
			</label>
		</div>

		<div v-if="from && from === to" class="flex rounded-full border border-line-control p-0.5 bg-surface w-fit">
			<button
				v-for="opt in ['Full', 'First half', 'Second half']"
				:key="opt"
				type="button"
				class="h-8 px-3 rounded-full text-sm"
				:class="halfChoice === opt ? 'bg-ink text-surface' : 'text-ink-nav'"
				@click="halfChoice = opt"
			>
				{{ opt }}
			</button>
		</div>

		<!-- live summary -->
		<div v-if="from && to" class="rounded-card border border-line p-4 flex flex-col gap-1 text-sm" data-testid="leave-summary">
			<div class="flex justify-between"><span class="text-ink-soft">Working days</span><span class="font-semibold tnum">{{ summary.workingDays }}</span></div>
			<div class="flex justify-between"><span class="text-ink-soft">Balance after</span><span class="font-semibold tnum">{{ summary.balanceAfter }}</span></div>
		</div>

		<div v-if="summary.over" class="rounded-card bg-warn-bg text-warn-ink p-3 text-sm" data-testid="over-balance">
			This is more than your {{ leaveType }} balance. Pick a shorter range, or choose a "Leave Without Pay" type if your company has one.
		</div>

		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Reason <span class="text-ink-label font-normal">(optional)</span></span>
			<textarea v-model="reason" rows="3" placeholder="Shared with your approver" class="p-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>

		<Button type="submit" variant="solid" data-testid="leave-submit" :disabled="!canSubmit">
			Submit<span v-if="summary.workingDays"> · {{ summary.workingDays }} working day{{ summary.workingDays === 1 ? "" : "s" }}</span>
		</Button>
	</form>
</template>

<script setup>
import { ref, computed, watch, onMounted } from "vue"
import { call } from "@/data/call"
import { toastBus } from "@/data/toastBus"
import { leaveRequestSummary } from "@/utils/leave"
import Button from "@/components/ui/Button.vue"

const props = defineProps({
	employee: { type: String, default: "" },
	balanceMap: { type: Object, default: () => ({}) },
	holidays: { type: Array, default: () => [] },
})
const emit = defineEmits(["submitted"])

const types = computed(() => Object.keys(props.balanceMap))
const leaveType = ref("")
const from = ref("")
const to = ref("")
const halfChoice = ref("Full")
const reason = ref("")
const pending = ref(false)

// default to the first leave type once balances arrive
watch(types, (t) => { if (!leaveType.value && t.length) leaveType.value = t[0] }, { immediate: true })

// Leave Approver is mandatory on Leave Application — resolve the employee's approver
// (same endpoint the Desk/old form uses) and send it with the request.
const leaveApprover = ref("")
onMounted(async () => {
	if (!props.employee) return
	try {
		const d = await call("hrms.api.get_leave_approval_details", { employee: props.employee })
		leaveApprover.value = (d && d.leave_approver) || ""
	} catch (e) {}
})

const balance = computed(() => Number(props.balanceMap[leaveType.value]?.balance_leaves) || 0)
const isHalf = computed(() => !!from.value && from.value === to.value && halfChoice.value !== "Full")
const summary = computed(() =>
	leaveRequestSummary({ from: from.value, to: to.value, holidays: props.holidays, balance: balance.value, halfDay: isHalf.value })
)
// You can't request more than your balance in a given type (ERPNext rejects it); the
// over-balance path needs a dedicated Leave Without Pay leave type, chosen above.
const canSubmit = computed(() => !pending.value && leaveType.value && from.value && to.value && to.value >= from.value && !summary.value.over)

async function submit() {
	if (!canSubmit.value) return
	pending.value = true
	try {
		await call("frappe.client.insert", {
			doc: {
				doctype: "Leave Application",
				employee: props.employee,
				leave_type: leaveType.value,
				from_date: from.value,
				to_date: to.value,
				leave_approver: leaveApprover.value || undefined,
				half_day: isHalf.value ? 1 : 0,
				half_day_date: isHalf.value ? from.value : null,
				half_day_session: isHalf.value ? (halfChoice.value === "First half" ? "First Half" : "Second Half") : null,
				// description is required on Leave Application; fall back to a sensible default
				description: reason.value.trim() || `${leaveType.value} request`,
			},
		})
		toastBus.emit({ type: "success", message: "Leave request submitted" })
		emit("submitted")
	} catch (e) {
		toastBus.emit({ type: "error", message: (e && e.message) || "Couldn't submit your leave" })
	} finally {
		pending.value = false
	}
}
</script>
