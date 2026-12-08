<template>
	<form class="flex flex-col gap-4" @submit.prevent="submit">
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Expense type</span>
			<select v-model="type" data-testid="exp-type" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm">
				<option v-for="t in expenseTypes" :key="t.name" :value="t.name">{{ t.name }}</option>
			</select>
		</label>
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Purpose <span class="text-ink-label font-normal">(optional)</span></span>
			<input v-model="purpose" data-testid="exp-purpose" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Amount (PKR)</span>
			<input v-model.number="amount" type="number" min="0" data-testid="exp-amount" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Date</span>
			<input v-model="date" type="date" data-testid="exp-date" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
		</label>

		<!-- Approver: pick who approves the claim (defaulting to the assigned one). -->
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Expense approver <span v-if="approverMandatory" class="text-warn-ink">*</span></span>
			<select v-model="approver" data-testid="exp-approver" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm">
				<option v-if="!approverOptions.length" value="">No approver available</option>
				<option v-for="opt in approverOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
			</select>
		</label>
		<ApproverNote :approvers="[{ label: 'Will be approved by', name: approverName }]" />

		<!-- Receipt attachment (the old form's attachment view). -->
		<label class="flex flex-col gap-1.5">
			<span class="text-sm font-medium">Receipt <span class="text-ink-label font-normal">(optional)</span></span>
			<input type="file" data-testid="exp-attachment" accept=".jpg,.jpeg,.png,.pdf,.txt,.doc,.docx" class="text-sm" @change="onFile" />
			<span v-if="file" class="text-xs text-ink-soft">{{ file.name }}</span>
		</label>

		<Button type="submit" variant="solid" data-testid="exp-submit" :disabled="!canSubmit">Submit claim</Button>
	</form>
</template>

<script setup>
import { ref, computed, watch, onMounted } from "vue"
import { call } from "@/data/call"
import { expenseApprover as resolveExpenseApprover } from "@/data/approvers"
import { attachFileToDoc } from "@/data/files"
import { toastBus } from "@/data/toastBus"
import Button from "@/components/ui/Button.vue"
import ApproverNote from "@/components/doc/ApproverNote.vue"

const props = defineProps({
	employee: { type: String, default: "" },
	company: { type: String, default: "" },
	expenseTypes: { type: Array, default: () => [] },
})
const emit = defineEmits(["submitted"])

const type = ref(props.expenseTypes[0]?.name || "")
// Types are fetched async by the parent — default to the first one once they arrive.
watch(
	() => props.expenseTypes,
	(list) => { if (!type.value && list && list.length) type.value = list[0].name },
	{ immediate: true }
)
const purpose = ref("")
const amount = ref(null)
const date = ref("")
const file = ref(null)
const pending = ref(false)

const approver = ref("")
const approverOptions = ref([])
const approverMandatory = ref(false)
onMounted(async () => {
	if (!props.employee) return
	try {
		const a = await resolveExpenseApprover(props.employee)
		approverOptions.value = a.options
		approverMandatory.value = a.mandatory
		approver.value = a.name || (a.options[0] && a.options[0].value) || ""
	} catch (e) {}
})
const approverName = computed(() => {
	const hit = approverOptions.value.find((o) => o.value === approver.value)
	return hit ? hit.label : ""
})

function onFile(e) {
	file.value = (e.target.files && e.target.files[0]) || null
}

const canSubmit = computed(
	() =>
		!pending.value &&
		!!type.value &&
		!!amount.value &&
		!!date.value &&
		// the backend rejects the insert when an expense approver is mandatory and none is set
		(!approverMandatory.value || !!approver.value)
)

async function submit() {
	if (!canSubmit.value) return
	pending.value = true
	// Claim is created first; the receipt is a second call. If the insert succeeds we
	// must not report the whole operation as failed (that makes the employee resubmit
	// and create a duplicate) — the claim already exists.
	try {
		const res = await call("frappe.client.insert", {
			doc: {
				doctype: "Expense Claim",
				employee: props.employee,
				company: props.company,
				posting_date: date.value,
				exchange_rate: 1,
				expense_approver: approver.value || undefined,
				expenses: [
					{
						expense_type: type.value,
						expense_date: date.value,
						amount: amount.value,
						sanctioned_amount: amount.value,
						description: purpose.value,
					},
				],
			},
		})
		if (file.value && res && res.name) {
			try {
				await attachFileToDoc(file.value, { doctype: "Expense Claim", name: res.name })
			} catch (upErr) {
				toastBus.emit({ type: "error", message: "Claim created, but the receipt didn't upload — open the claim and re-attach it." })
				emit("submitted")
				return
			}
		}
		toastBus.emit({ type: "success", message: "Expense claim submitted" })
		emit("submitted")
	} catch (e) {
		toastBus.emit({ type: "error", message: (e && e.message) || "Couldn't submit the claim" })
	} finally {
		pending.value = false
	}
}
</script>
