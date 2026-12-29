<template>
	<span class="inline-flex items-center gap-1.5 text-xs font-semibold px-2 py-0.5 rounded-full" :style="style">
		<slot>{{ label }}</slot>
	</span>
</template>

<script setup>
import { computed } from "vue"
const props = defineProps({ label: String, tone: { type: String, default: "info" } })
const style = computed(() => {
	const m = {
		info: { bg: "var(--info-bg)", ink: "var(--info-text)" },
		warn: { bg: "var(--warn-bg)", ink: "var(--warn-text)" },
		success: { bg: "var(--accent-soft-bg)", ink: "var(--accent-soft-text)" },
		holiday: { bg: "var(--holiday-bg)", ink: "var(--holiday-text)" },
		danger: { bg: "var(--danger-bg)", ink: "var(--danger-text)" },
		neutral: { bg: "var(--fill-muted)", ink: "var(--text-secondary)" },
	}
	const t = m[props.tone] || m.info
	return { background: t.bg, color: t.ink }
})
</script>
