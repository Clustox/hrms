<template>
	<span class="rounded-full flex items-center justify-center font-semibold shrink-0" :class="sizeClass" :style="style">{{ initials }}</span>
</template>

<script setup>
import { computed } from "vue"
const props = defineProps({
	name: { type: String, default: "" },
	tint: String,
	ink: String,
	size: { type: String, default: "md" },
})
const initials = computed(() => {
	const p = (props.name || "").trim().split(/\s+/).filter(Boolean)
	return p.length ? (p[0][0] + (p[1]?.[0] || "")).toUpperCase() : "U"
})
const sizeClass = computed(() => ({ sm: "w-8 h-8 text-xs", md: "w-9 h-9 text-sm", lg: "w-12 h-12 text-base" }[props.size]))
const style = computed(() => ({ background: props.tint || "var(--accent-soft-bg)", color: props.ink || "var(--accent-soft-text)" }))
</script>
