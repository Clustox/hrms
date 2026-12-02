<template>
	<form class="grid grid-cols-2 gap-4" @submit.prevent="onSubmit">
		<DocField
			v-for="f in visibleFields"
			:key="f.fieldname"
			:field="f"
			:model-value="model[f.fieldname]"
			:read-only="readOnly"
			@update:model-value="(v) => update(f, v)"
		/>
		<div v-if="!readOnly" class="col-span-full pt-1">
			<Button type="submit" variant="solid" class="w-full" :data-testid="submitTestid" :disabled="pending">
				{{ submitLabel }}
			</Button>
		</div>
	</form>
</template>

<script setup>
import { reactive, computed, watch } from "vue"
import DocField from "@/components/doc/DocField.vue"
import Button from "@/components/ui/Button.vue"
import { coerceOut, coerceIn } from "@/utils/docValues"

const props = defineProps({
	fields: { type: Array, default: () => [] },
	modelValue: { type: Object, default: () => ({}) },
	readOnly: { type: Boolean, default: false },
	submitLabel: { type: String, default: "Submit" },
	submitTestid: { type: String, default: "docform-submit" },
	pending: { type: Boolean, default: false },
})
const emit = defineEmits(["update:modelValue", "submit"])

const model = reactive({ ...props.modelValue })
watch(
	() => props.modelValue,
	(v) => Object.assign(model, v || {}),
	{ deep: true }
)

const visibleFields = computed(() => props.fields.filter((f) => !f.hidden))

function update(field, value) {
	model[field.fieldname] = coerceIn(field, value)
	emit("update:modelValue", { ...model })
}

function onSubmit() {
	const payload = {}
	for (const f of props.fields) {
		if (f.fieldtype === "Section Break") continue
		payload[f.fieldname] = coerceOut(f, model[f.fieldname])
	}
	emit("submit", payload)
}
</script>
