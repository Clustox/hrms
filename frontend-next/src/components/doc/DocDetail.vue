<template>
	<div class="flex flex-col gap-5" data-testid="doc-detail">
		<div v-if="loading" class="text-sm text-ink-soft">Loading…</div>

		<template v-else-if="loadError">
			<Card class="p-5 text-sm text-warn-ink">{{ loadError }}</Card>
		</template>

		<template v-else>
			<div class="flex items-center justify-between gap-3">
				<h2 class="font-display text-2xl font-semibold tracking-tight">{{ doctype }}</h2>
				<Pill v-if="statusText" :tone="statusTone" :label="statusText" />
			</div>

			<Card class="p-5">
				<DocForm :fields="formFields" v-model="model" :read-only="!canEdit" :pending="busy" submit-label="Save changes" submit-testid="docdetail-save" @submit="onSave" />
			</Card>

			<div class="flex flex-wrap gap-3">
				<Button v-if="canWithdraw" variant="subtle" data-testid="docdetail-withdraw" :disabled="busy" @click="onWithdraw">
					Withdraw request
				</Button>
				<Button v-if="canCancelApproved" variant="outline" data-testid="docdetail-cancel" :disabled="busy" @click="onCancel">
					Cancel {{ doctype }}
				</Button>
				<template v-if="canDecide">
					<Button variant="solid" data-testid="docdetail-approve" :disabled="busy" @click="onApprove">Approve</Button>
					<Button variant="subtle" data-testid="docdetail-reject" :disabled="busy" @click="onReject">Reject</Button>
				</template>
			</div>
		</template>
	</div>
</template>

<script setup>
import { ref, computed, watch } from "vue"
import { useSessionStore } from "@/stores/session"
import { useDoctypeFields } from "@/composables/useDoctypeFields"
import { getDoc, getDocPermissions, saveDoc, submitDoc, cancelDoc, withdrawDraft } from "@/data/doc"
import { coerceOut } from "@/utils/docValues"
import { toastBus } from "@/data/toastBus"
import DocForm from "@/components/doc/DocForm.vue"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"
import Pill from "@/components/ui/Pill.vue"

const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
})
const emit = defineEmits(["changed"])

const session = useSessionStore()
const { load } = useDoctypeFields()

const loading = ref(true)
const loadError = ref("")
const busy = ref(false)
const fields = ref([])
const doc = ref({})
const perms = ref({})
const model = ref({})

async function loadAll() {
	loading.value = true
	loadError.value = ""
	try {
		const [f, d, p] = await Promise.all([load(props.doctype), getDoc(props.doctype, props.name), getDocPermissions(props.doctype, props.name)])
		fields.value = f || []
		doc.value = d || {}
		perms.value = p || {}
		model.value = { ...doc.value }
	} catch (e) {
		loadError.value = (e && e.message) || "Couldn't load this request."
	} finally {
		loading.value = false
	}
}
watch(() => [props.doctype, props.name], loadAll, { immediate: true })

const docstatus = computed(() => Number(doc.value.docstatus ?? 0))
const statusText = computed(() => doc.value.status || doc.value.approval_status || "")
const statusTone = computed(
	() => ({ Approved: "success", Open: "info", Pending: "info", Rejected: "warn", Cancelled: "neutral" }[statusText.value] || "info")
)
const isOwner = computed(() => doc.value.employee && doc.value.employee === session.employee)

// The status-field lifecycle (Approve/Reject/Withdraw via a `status` select) only
// applies to doctypes whose approval IS the `status` field. Expense Claim uses a
// different field (approval_status / a custom workflow), so it is view-only here —
// matching the plan (Expense Claim detail renders read-only).
const STATUS_LIFECYCLE = ["Leave Application", "Attendance Request"]
const isStatusLifecycle = computed(() => STATUS_LIFECYCLE.includes(props.doctype))

// Editable form fields: skip the raw status Select and meta-read-only fields
// (the status badge shows status; approvers act via the buttons below).
const formFields = computed(() => fields.value.filter((f) => f.fieldname !== "status" && !f.read_only))

// Only the owner edits their own pending draft. An approver/HR views read-only and
// acts via Approve/Reject/Cancel (matches the old app's setFormReadOnly for approvers).
const canEdit = computed(
	() => isStatusLifecycle.value && isOwner.value && !!perms.value.write && docstatus.value === 0 && statusText.value !== "Cancelled"
)
const canWithdraw = computed(
	() => isStatusLifecycle.value && isOwner.value && docstatus.value === 0 && statusText.value !== "Cancelled"
)
const canDecide = computed(
	() =>
		isStatusLifecycle.value &&
		!isOwner.value &&
		!!perms.value.submit &&
		docstatus.value === 0 &&
		(statusText.value || "Pending") !== "Rejected" &&
		statusText.value !== "Cancelled"
)
const canCancelApproved = computed(() => !!perms.value.cancel && docstatus.value === 1)

async function run(fn, successMsg) {
	if (busy.value) return
	busy.value = true
	try {
		await fn()
		toastBus.emit({ type: "success", message: successMsg })
		emit("changed")
		await loadAll()
	} catch (e) {
		toastBus.emit({ type: "error", message: (e && e.message) || "Something went wrong" })
	} finally {
		busy.value = false
	}
}

// Change detection is on the raw control values; the value SENT is coerced to the
// shape Frappe expects (Check->0/1, empty Link/Select/Date->null, numbers), so an
// edited field saves correctly instead of as "", a boolean, or a numeric string.
function changedFields() {
	const out = {}
	for (const f of formFields.value) {
		if (model.value[f.fieldname] !== doc.value[f.fieldname]) out[f.fieldname] = coerceOut(f, model.value[f.fieldname])
	}
	return out
}

const onSave = () =>
	run(async () => {
		const changes = changedFields()
		if (Object.keys(changes).length) await saveDoc(props.doctype, props.name, changes)
	}, "Saved")
const onWithdraw = () => run(() => withdrawDraft(props.doctype, props.name), "Request withdrawn")
const onCancel = () => run(() => cancelDoc(props.doctype, props.name), `${props.doctype} cancelled`)
const onReject = () => run(() => saveDoc(props.doctype, props.name, { status: "Rejected" }), "Rejected")
const onApprove = () =>
	run(async () => {
		await saveDoc(props.doctype, props.name, { status: "Approved" })
		const fresh = await getDoc(props.doctype, props.name)
		await submitDoc(fresh)
	}, "Approved")
</script>
