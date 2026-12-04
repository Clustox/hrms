<template>
	<router-link :to="href" class="block border border-line rounded-card p-5 bg-surface text-ink transition-all hover:-translate-y-0.5 hover:shadow-[0_14px_30px_-18px_rgba(14,17,22,.35)]">
		<div class="flex justify-between items-center">
			<span class="text-[13px] font-medium text-ink-soft">{{ label }}</span>
			<span v-if="tag" class="text-xs font-semibold px-2 py-0.5 rounded-full" :style="tagStyle">{{ tag }}</span>
		</div>
		<div class="flex items-baseline gap-1.5 mt-3">
			<span class="font-display text-4xl font-semibold tnum">{{ value }}</span>
			<span class="text-sm text-ink-soft">{{ unit }}</span>
		</div>
		<ProgressBar class="mt-3" :pct="pct" :tone="tone" />
		<span class="block text-[13px] text-ink-soft mt-2">{{ foot }}</span>
	</router-link>
</template>

<script setup>
import { computed } from "vue"
import ProgressBar from "./ProgressBar.vue"

const props = defineProps({
	label: String,
	value: [Number, String],
	unit: String,
	tag: String,
	tagTone: { type: String, default: "info" },
	pct: { type: [Number, String], default: 0 },
	tone: { type: String, default: "accent" },
	foot: String,
	href: { type: String, default: "#" },
})

const tagStyle = computed(() => {
	const map = {
		low: { bg: "var(--warn-bg)", ink: "var(--warn-text)" },
		warn: { bg: "var(--warn-bg)", ink: "var(--warn-text)" },
		ok: { bg: "var(--accent-soft-bg)", ink: "var(--accent-soft-text)" },
		good: { bg: "var(--accent-soft-bg)", ink: "var(--accent-soft-text)" },
		"on track": { bg: "var(--accent-soft-bg)", ink: "var(--accent-soft-text)" },
		info: { bg: "var(--info-bg)", ink: "var(--info-text)" },
		pending: { bg: "var(--info-bg)", ink: "var(--info-text)" },
	}
	const t = map[(props.tagTone || "info").toLowerCase()] || map.info
	return { background: t.bg, color: t.ink }
})
</script>
