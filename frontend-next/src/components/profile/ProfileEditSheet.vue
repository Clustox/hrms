<template>
	<SideSheet :open="open" title="Edit details" @close="$emit('close')">
		<form class="flex flex-col gap-5" data-testid="profile-edit" @submit.prevent="submit">
			<section class="flex flex-col gap-3">
				<span class="text-xs font-semibold uppercase tracking-wide text-ink-label">Contact</span>
				<label class="flex flex-col gap-1.5">
					<span class="text-sm font-medium">Personal email</span>
					<input v-model="form.personal_email" type="email" data-testid="edit-personal-email" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
				</label>
				<label class="flex flex-col gap-1.5">
					<span class="text-sm font-medium">Mobile</span>
					<input v-model="form.cell_number" data-testid="edit-cell" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
				</label>
				<label class="flex flex-col gap-1.5">
					<span class="text-sm font-medium">Current address</span>
					<textarea v-model="form.current_address" rows="2" class="p-3 rounded-control border border-line-control bg-surface text-sm" />
				</label>
				<label class="flex flex-col gap-1.5">
					<span class="text-sm font-medium">Permanent address</span>
					<textarea v-model="form.permanent_address" rows="2" class="p-3 rounded-control border border-line-control bg-surface text-sm" />
				</label>
			</section>

			<section class="flex flex-col gap-3">
				<span class="text-xs font-semibold uppercase tracking-wide text-ink-label">Emergency contact</span>
				<label class="flex flex-col gap-1.5">
					<span class="text-sm font-medium">Name</span>
					<input v-model="form.person_to_be_contacted" data-testid="edit-emergency-name" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
				</label>
				<div class="grid grid-cols-2 gap-3">
					<label class="flex flex-col gap-1.5">
						<span class="text-sm font-medium">Phone</span>
						<input v-model="form.emergency_phone_number" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
					</label>
					<label class="flex flex-col gap-1.5">
						<span class="text-sm font-medium">Relationship</span>
						<input v-model="form.relation" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm" />
					</label>
				</div>
			</section>

			<section class="flex flex-col gap-3">
				<span class="text-xs font-semibold uppercase tracking-wide text-ink-label">Personal</span>
				<label class="flex flex-col gap-1.5">
					<span class="text-sm font-medium">Marital status</span>
					<select v-model="form.marital_status" class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm">
						<option value="">—</option>
						<option v-for="opt in ['Single', 'Married', 'Divorced', 'Widowed']" :key="opt" :value="opt">{{ opt }}</option>
					</select>
				</label>
				<label class="flex flex-col gap-1.5">
					<span class="text-sm font-medium">Bio</span>
					<textarea v-model="form.bio" rows="3" placeholder="A short note about you" class="p-3 rounded-control border border-line-control bg-surface text-sm" />
				</label>
			</section>

			<div v-if="error" class="rounded-card bg-warn-bg text-warn-ink p-3 text-sm">{{ error }}</div>

			<div class="flex gap-3">
				<Button type="button" variant="ghost" class="flex-1" @click="$emit('close')">Cancel</Button>
				<Button type="submit" variant="solid" class="flex-1" data-testid="edit-save" :disabled="saving">
					{{ saving ? "Saving…" : "Save changes" }}
				</Button>
			</div>
		</form>
	</SideSheet>
</template>

<script setup>
import { ref, watch } from "vue"
import SideSheet from "@/components/overlay/SideSheet.vue"
import Button from "@/components/ui/Button.vue"

const FIELDS = [
	"personal_email", "cell_number", "current_address", "permanent_address",
	"person_to_be_contacted", "emergency_phone_number", "relation",
	"marital_status", "bio",
]

const props = defineProps({
	open: { type: Boolean, default: false },
	employee: { type: Object, default: () => ({}) },
	saving: { type: Boolean, default: false },
	error: { type: String, default: "" },
})
const emit = defineEmits(["close", "save"])

const form = ref({})
watch(
	() => props.open,
	(isOpen) => {
		if (isOpen) form.value = Object.fromEntries(FIELDS.map((k) => [k, props.employee?.[k] ?? ""]))
	},
	{ immediate: true }
)

function submit() {
	// Send only the fields that actually changed, so an untouched field at
	// permlevel 1 isn't needlessly rewritten.
	const changed = {}
	for (const k of FIELDS) {
		const cur = props.employee?.[k] ?? ""
		if ((form.value[k] ?? "") !== cur) changed[k] = form.value[k]
	}
	emit("save", changed)
}
</script>
