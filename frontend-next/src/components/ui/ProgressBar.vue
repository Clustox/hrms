<template>
	<div class="h-1.5 rounded-full bg-muted overflow-hidden">
		<div data-testid="bar-fill" class="h-full rounded-full transition-[width] duration-700" :style="{ width: clamped + '%', background: barColor }" />
	</div>
</template>

<script setup>
import { computed } from "vue"

const props = defineProps({
	pct: { type: [Number, String], default: 0 },
	tone: { type: String, default: "accent" },
})

const clamped = computed(() => {
	const n = typeof props.pct === "string" ? parseFloat(props.pct) : props.pct
	return Math.max(0, Math.min(100, Number.isFinite(n) ? n : 0))
})

const barColor = computed(
	() =>
		({ accent: "var(--accent)", ink: "var(--text-primary)", warn: "var(--warn-bar)", info: "var(--info-bar)" }[props.tone] ||
			"var(--accent)")
)
</script>
