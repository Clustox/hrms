<template>
	<span v-if="label" class="inline-flex items-center gap-0.5 text-xs text-ink-soft font-normal" :title="label">
		<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11z" /><circle cx="12" cy="10" r="2.5" /></svg>
		{{ label }}
	</span>
</template>

<script setup>
import { computed } from "vue"
import { formatLocation } from "@/utils/attendance"

const props = defineProps({ value: { type: [String, Object], default: "" } })
const label = computed(() => formatLocation(props.value))
</script>
