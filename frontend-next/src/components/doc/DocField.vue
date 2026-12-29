<template>
	<!-- Section Break -> subheading, spans the row -->
	<div v-if="field.fieldtype === 'Section Break'" class="col-span-full pt-2">
		<h3 class="text-sm font-semibold text-ink-soft tracking-wide uppercase">{{ field.label }}</h3>
	</div>

	<label v-else class="flex flex-col gap-1.5" :class="spanClass">
		<span class="text-sm font-medium">
			{{ field.label }}<span v-if="field.reqd" class="text-warn-ink"> *</span>
		</span>

		<!-- Table: read-only summary (generic child-table editing is out of scope) -->
		<div v-if="field.fieldtype === 'Table'" class="rounded-control border border-line p-2 text-sm text-ink-soft">
			<span v-if="rows.length">{{ rows.length }} row{{ rows.length === 1 ? "" : "s" }}</span>
			<span v-else>—</span>
		</div>

		<input
			v-else-if="field.fieldtype === 'Check'"
			type="checkbox"
			class="h-5 w-5 rounded border border-line-control self-start"
			:checked="!!modelValue"
			:disabled="readOnly"
			@change="$emit('update:modelValue', $event.target.checked)"
		/>

		<select
			v-else-if="field.fieldtype === 'Select'"
			class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm"
			:value="modelValue"
			:disabled="readOnly"
			@change="$emit('update:modelValue', $event.target.value)"
		>
			<option value="">—</option>
			<option v-for="opt in selectOptions" :key="opt" :value="opt">{{ opt }}</option>
		</select>

		<input
			v-else-if="inputType"
			:type="inputType"
			class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm"
			:value="modelValue"
			:disabled="readOnly"
			@input="$emit('update:modelValue', $event.target.value)"
		/>

		<textarea
			v-else-if="isTextArea"
			rows="3"
			class="p-3 rounded-control border border-line-control bg-surface text-sm"
			:value="modelValue"
			:disabled="readOnly"
			@input="$emit('update:modelValue', $event.target.value)"
		/>

		<input
			v-else
			type="text"
			class="h-11 px-3 rounded-control border border-line-control bg-surface text-sm"
			:value="modelValue"
			:disabled="readOnly"
			@input="$emit('update:modelValue', $event.target.value)"
		/>
	</label>
</template>

<script setup>
import { computed } from "vue"

const props = defineProps({
	field: { type: Object, required: true },
	modelValue: { default: "" },
	readOnly: { type: Boolean, default: false },
})
defineEmits(["update:modelValue"])

const INPUT_TYPE = { Date: "date", Datetime: "datetime-local", Time: "time", Int: "number", Float: "number", Currency: "number" }
const TEXTAREA = ["Text", "Small Text", "Long Text", "Text Editor"]

const inputType = computed(() => INPUT_TYPE[props.field.fieldtype] || null)
const isTextArea = computed(() => TEXTAREA.includes(props.field.fieldtype))
const selectOptions = computed(() =>
	String(props.field.options || "")
		.split("\n")
		.map((o) => o.trim())
		.filter(Boolean)
)
const rows = computed(() => (Array.isArray(props.modelValue) ? props.modelValue : []))
const spanClass = computed(() =>
	isTextArea.value || props.field.fieldtype === "Table" ? "col-span-full" : ""
)
</script>
