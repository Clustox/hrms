<template>
	<SideSheet :open="open" :title="title" @close="$emit('close')">
		<div class="flex flex-col gap-4" data-testid="child-editor">
			<p class="text-sm text-ink-soft">{{ subtitle }}</p>

			<div
				v-for="(row, i) in draft"
				:key="i"
				class="rounded-card border border-line p-4 flex flex-col gap-3"
				:data-testid="`child-row-${i}`"
			>
				<div class="flex items-center justify-between">
					<span class="text-xs font-semibold uppercase tracking-wide text-ink-label">{{ addLabel }} {{ i + 1 }}</span>
					<button
						type="button"
						class="text-xs text-warn-ink hover:underline"
						:data-testid="`child-remove-${i}`"
						@click="remove(i)"
					>
						Remove
					</button>
				</div>
				<div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
					<label v-for="f in fields" :key="f.key" class="flex flex-col gap-1.5" :class="f.wide ? 'sm:col-span-2' : ''">
						<span class="text-sm font-medium">{{ f.label }}</span>
						<select
							v-if="f.type === 'select'"
							v-model="row[f.key]"
							class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm"
						>
							<option value="">—</option>
							<option v-for="opt in f.options" :key="opt" :value="opt">{{ opt }}</option>
						</select>
						<input
							v-else
							v-model="row[f.key]"
							:type="f.type === 'number' ? 'number' : 'text'"
							:placeholder="f.placeholder || ''"
							class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm"
						/>
					</label>
				</div>
			</div>

			<button
				type="button"
				class="rounded-card border border-dashed border-line text-accent bg-muted py-3 text-sm font-medium hover:bg-subtle"
				data-testid="child-add"
				@click="add"
			>
				+ Add {{ addLabel }}
			</button>

			<div v-if="error" class="rounded-card bg-warn-bg text-warn-ink p-3 text-sm">{{ error }}</div>

			<div class="flex gap-3">
				<Button variant="ghost" class="flex-1" @click="$emit('close')">Cancel</Button>
				<Button variant="solid" class="flex-1" data-testid="child-save" :disabled="saving" @click="submit">
					{{ saving ? "Saving…" : "Save" }}
				</Button>
			</div>
		</div>
	</SideSheet>
</template>

<script setup>
import { ref, watch } from "vue"
import SideSheet from "@/components/overlay/SideSheet.vue"
import Button from "@/components/ui/Button.vue"

const props = defineProps({
	open: { type: Boolean, default: false },
	title: { type: String, default: "" },
	subtitle: { type: String, default: "" },
	addLabel: { type: String, default: "entry" },
	rows: { type: Array, default: () => [] },
	fields: { type: Array, default: () => [] }, // [{ key, label, type, options?, wide?, placeholder? }]
	saving: { type: Boolean, default: false },
	error: { type: String, default: "" },
})
const emit = defineEmits(["close", "save"])

const draft = ref([])

// Re-seed the editable copy each time the sheet opens, so Cancel always
// discards and re-opening starts from the saved rows (deep clone — never
// mutate the parent's rows in place).
const blankRow = () => Object.fromEntries(props.fields.map((f) => [f.key, ""]))
watch(
	() => props.open,
	(isOpen) => {
		if (isOpen) draft.value = (props.rows || []).map((r) => ({ ...blankRow(), ...r }))
	},
	{ immediate: true }
)

function add() {
	draft.value.push(blankRow())
}
function remove(i) {
	draft.value.splice(i, 1)
}
function submit() {
	// Drop entirely-empty rows so an accidental "Add" with no input isn't saved.
	const cleaned = draft.value.filter((r) => props.fields.some((f) => String(r[f.key] ?? "").trim() !== ""))
	emit("save", cleaned)
}
</script>
