<template>
	<div class="flex flex-col gap-5" data-testid="doc-detail">
		<div v-if="loading" class="text-sm text-ink-soft">Loading…</div>

		<template v-else-if="loadError">
			<Card class="p-5 text-sm text-warn-ink">{{ loadError }}</Card>
		</template>

		<template v-else>
			<div class="flex items-center justify-between gap-3">
				<div class="flex items-center gap-3 min-w-0">
					<Avatar v-if="employeeName" :name="employeeName" size="md" />
					<div class="min-w-0">
						<h2 class="font-display text-2xl font-semibold tracking-tight truncate">{{ doctype }}</h2>
						<p v-if="employeeName" class="text-sm text-ink-soft truncate" data-testid="detail-employee">{{ employeeName }}</p>
					</div>
				</div>
				<Pill v-if="statusText" :tone="statusTone" :label="statusText" />
			</div>

			<!-- Owner editing a pending draft: the curated edit form. -->
			<Card v-if="canEdit" class="p-5">
				<DocForm :fields="formFields" v-model="model" :pending="busy" submit-label="Save changes" submit-testid="docdetail-save" @submit="onSave" />
			</Card>

			<!-- Everyone else (approver, submitted, view-only): a clean key/value
			     summary instead of a raw disabled Desk form. -->
			<template v-else>
				<Card class="p-5">
					<dl v-if="detail.rows.length" class="grid grid-cols-1 sm:grid-cols-2 gap-x-8 gap-y-4" data-testid="detail-summary">
						<div v-for="row in detail.rows" :key="row.fieldname" class="flex flex-col gap-1">
							<dt class="text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-label">{{ row.label }}</dt>
							<dd class="text-sm text-ink whitespace-pre-wrap break-words">{{ row.value }}</dd>
						</div>
					</dl>
					<div v-else class="text-sm text-ink-soft">No further details.</div>
				</Card>

				<Card v-for="t in detail.tables" :key="t.fieldname" class="p-5" data-testid="detail-table">
					<h3 class="font-medium text-sm mb-3">{{ t.label }}</h3>
					<div class="overflow-x-auto -mx-1">
						<table class="w-full text-sm border-collapse">
							<thead>
								<tr>
									<th v-for="c in t.columns" :key="c.fieldname" class="text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-label px-1 pb-2" :class="isNumericCol(c) ? 'text-right' : 'text-left'">{{ c.label }}</th>
								</tr>
							</thead>
							<tbody>
								<tr v-for="(r, i) in t.rows" :key="i" class="border-t border-line-divider">
									<td v-for="c in t.columns" :key="c.fieldname" class="px-1 py-2 align-top" :class="isNumericCol(c) ? 'text-right tabular-nums' : 'text-left'">{{ r[c.fieldname] || "—" }}</td>
								</tr>
							</tbody>
						</table>
					</div>
				</Card>
			</template>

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
import { getDoc, getDocPermissions, saveDoc, cancelDoc, withdrawDraft } from "@/data/doc"
import { call } from "@/data/call"
import { coerceOut } from "@/utils/docValues"
import { detailView, detailSummaryFields } from "@/utils/detailView"
import { toastBus } from "@/data/toastBus"
import DocForm from "@/components/doc/DocForm.vue"
import Card from "@/components/ui/Card.vue"
import Button from "@/components/ui/Button.vue"
import Pill from "@/components/ui/Pill.vue"
import Avatar from "@/components/ui/Avatar.vue"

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
// Whose request this is — an approver viewing a report's Leave/WFH request needs
// the name in the header, since the curated summary omits it.
const employeeName = computed(() => doc.value.employee_name || "")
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
// (the status badge shows status; approvers act via the buttons below). When the
// doctype has a curated allowlist, the edit form is shaped to it too — so an owner
// never sees naming_series / letter_head / currency while editing a draft.
const formFields = computed(() => {
	const allow = detailSummaryFields(props.doctype)
	return fields.value.filter(
		(f) => f.fieldname !== "status" && !f.read_only && (!allow || allow.includes(f.fieldname))
	)
})

// Curated read-only presentation (key/value rows + child-table item lists).
const detail = computed(() => detailView(props.doctype, fields.value, doc.value))
const isNumericCol = (c) => /amount|sanctioned|claimed|total|days|qty|rate/.test(c.fieldname)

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
// Approvals go through the SAME manager-scoped endpoint the inbox uses
// (hrms.api.bulk_decision -> set_wfh_decision / _decide_leave, which check the
// approver then act with ignore_permissions). The old saveDoc(status)+submitDoc
// path relied on the doctype's STANDARD submit permission — which a manager on
// the Employee role doesn't have for a WFH Attendance Request — so approving a
// WFH request from the detail view failed ("not allowed to approve") while the
// inbox worked. Routing both through bulk_decision removes that divergence.
async function decide(decision) {
	const res = await call("hrms.api.bulk_decision", {
		items: JSON.stringify([{ doctype: props.doctype, name: props.name }]),
		decision,
	})
	if (res && res.failed && res.failed.length) throw new Error(res.failed[0].error || "Couldn't update the request")
}
const onReject = () => run(() => decide("reject"), "Rejected")
const onApprove = () => run(() => decide("approve"), "Approved")
</script>
