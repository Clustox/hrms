<template>
	<form class="flex flex-col gap-4" @submit.prevent="submit">
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Leave type</span>
			<select v-model="leaveType" data-testid="leave-type" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm">
				<option v-for="(b, type) in eligibleBalances" :key="type" :value="type">{{ type }} — {{ b.balance_leaves }} left</option>
			</select>
		</label>

		<div class="grid grid-cols-2 gap-3">
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">From</span>
				<DatePicker v-model="from" testid="leave-from" label="From date" />
			</label>
			<label class="flex flex-col gap-1.5">
				<span class="text-sm font-medium">To</span>
				<DatePicker v-model="to" testid="leave-to" :min="from" label="To date" />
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

		<!-- Approver: the employee picks who approves (defaulting to their assigned
		     approver) and sees the name before submitting. -->
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Leave approver <span v-if="approverMandatory" class="text-warn-ink">*</span></span>
			<select v-model="approver" data-testid="leave-approver" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm">
				<option v-if="!approverOptions.length" value="">No approver available</option>
				<option v-for="opt in approverOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
			</select>
		</label>
		<ApproverNote :approvers="[{ label: 'Will be approved by', name: approverName }]" />

		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Reason <span class="text-ink-label font-normal">(optional)</span></span>
			<textarea v-model="reason" rows="3" placeholder="Shared with your approver" class="p-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>

		<!-- Attachment: general attachment on the application (e.g. the medical
		     document Sick Leave over 2 days requires). -->
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">
				Attachment
				<span v-if="medicalDocRequired" class="text-warn-ink">(medical document required)</span>
				<span v-else class="text-ink-label font-normal">(optional)</span>
			</span>
			<input type="file" data-testid="leave-attachment" accept=".jpg,.jpeg,.png,.pdf,.txt,.doc,.docx" class="text-sm" @change="onFile" />
			<span v-if="file" class="text-xs text-ink-soft">{{ file.name }}</span>
		</label>
		<div v-if="medicalDocRequired && !file" class="rounded-card bg-warn-bg text-warn-ink p-3 text-sm" data-testid="attachment-required">
			Sick Leave for more than 2 days requires a medical document. Attach it before submitting.
		</div>

		<Button type="submit" variant="solid" data-testid="leave-submit" :disabled="!canSubmit">
			Submit<span v-if="summary.workingDays"> · {{ summary.workingDays }} working day{{ summary.workingDays === 1 ? "" : "s" }}</span>
		</Button>
	</form>
</template>

<script setup>
import { ref, computed, watch, onMounted } from "vue"
import { call } from "@/data/call"
import { leaveApprover as resolveLeaveApprover } from "@/data/approvers"
import { attachFileToDoc } from "@/data/files"
import { toastBus } from "@/data/toastBus"
import { leaveRequestSummary } from "@/utils/leave"
import Button from "@/components/ui/Button.vue"
import DatePicker from "@/components/ui/DatePicker.vue"
import ApproverNote from "@/components/doc/ApproverNote.vue"

const props = defineProps({
	employee: { type: String, default: "" },
	balanceMap: { type: Object, default: () => ({}) },
	holidays: { type: Array, default: () => [] },
})
const emit = defineEmits(["submitted"])

// You can only apply for types you're currently eligible for (applicable_after
// service gate). Ineligible types still show on the Leaves page as locked cards,
// but must not be requestable here. `eligible` absent => eligible (backwards-safe).
const eligibleBalances = computed(() =>
	Object.fromEntries(Object.entries(props.balanceMap).filter(([, b]) => b.eligible !== false))
)
const types = computed(() => Object.keys(eligibleBalances.value))
const leaveType = ref("")
const from = ref("")
const to = ref("")
const halfChoice = ref("Full")
const reason = ref("")
const file = ref(null)
const pending = ref(false)

// default to the first leave type once balances arrive
watch(types, (t) => { if (!leaveType.value && t.length) leaveType.value = t[0] }, { immediate: true })

// Leave Approver is mandatory on Leave Application — resolve the employee's approver
// (same endpoint the Desk/old form uses). We show the whole department list so the
// employee can pick, defaulting to their assigned approver, and show the name so
// they know who will act on the request before they submit.
const approver = ref("")
const approverOptions = ref([])
const approverMandatory = ref(false)
onMounted(async () => {
	if (!props.employee) return
	try {
		const a = await resolveLeaveApprover(props.employee)
		approverOptions.value = a.options
		approverMandatory.value = a.mandatory
		approver.value = a.name || (a.options[0] && a.options[0].value) || ""
	} catch (e) {}
})
const approverName = computed(() => {
	const hit = approverOptions.value.find((o) => o.value === approver.value)
	return hit ? hit.label : ""
})

const balance = computed(() => Number(props.balanceMap[leaveType.value]?.balance_leaves) || 0)
const isHalf = computed(() => !!from.value && from.value === to.value && halfChoice.value !== "Full")
const summary = computed(() =>
	leaveRequestSummary({ from: from.value, to: to.value, holidays: props.holidays, balance: balance.value, halfDay: isHalf.value })
)

// Policy: Sick Leave over 2 days needs a medical document attached (the backend
// enforces it on submit; we block early with a clear message).
const medicalDocRequired = computed(() => leaveType.value === "Sick Leave" && Number(summary.value.workingDays) > 2)

function onFile(e) {
	file.value = (e.target.files && e.target.files[0]) || null
}

// You can't request more than your balance in a given type (ERPNext rejects it); the
// over-balance path needs a dedicated Leave Without Pay leave type, chosen above.
const canSubmit = computed(
	() =>
		!pending.value &&
		leaveType.value &&
		from.value &&
		to.value &&
		to.value >= from.value &&
		!summary.value.over &&
		(!medicalDocRequired.value || !!file.value) &&
		// the backend rejects the insert itself when an approver is mandatory and none is set
		(!approverMandatory.value || !!approver.value)
)

async function submit() {
	if (!canSubmit.value) return
	pending.value = true
	// The Leave Application is created first; the attachment is a second call. If the
	// insert succeeds we must NOT report the whole thing as failed (that makes the
	// employee resubmit and create a duplicate) — the draft already exists.
	let created = false
	try {
		const res = await call("frappe.client.insert", {
			doc: {
				doctype: "Leave Application",
				employee: props.employee,
				leave_type: leaveType.value,
				from_date: from.value,
				to_date: to.value,
				leave_approver: approver.value || undefined,
				half_day: isHalf.value ? 1 : 0,
				half_day_date: isHalf.value ? from.value : null,
				half_day_session: isHalf.value ? (halfChoice.value === "First half" ? "First Half" : "Second Half") : null,
				// description is required on Leave Application; fall back to a sensible default
				description: reason.value.trim() || `${leaveType.value} request`,
			},
		})
		created = !!(res && res.name)
		if (file.value && created) {
			try {
				await attachFileToDoc(file.value, { doctype: "Leave Application", name: res.name })
			} catch (upErr) {
				// Draft exists but the document didn't attach — tell the truth so they
				// re-attach from the request instead of filing it again.
				toastBus.emit({ type: "error", message: "Leave created, but the attachment didn't upload — open the request and re-attach it." })
				emit("submitted")
				return
			}
		}
		toastBus.emit({ type: "success", message: "Leave request submitted" })
		emit("submitted")
	} catch (e) {
		toastBus.emit({ type: "error", message: (e && e.message) || "Couldn't submit your leave" })
	} finally {
		pending.value = false
	}
}
</script>
