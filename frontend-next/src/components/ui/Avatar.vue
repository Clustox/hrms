<template>
	<img v-if="src" :src="src" alt="" class="rounded-full object-cover shrink-0" :class="sizeClass" />
	<span v-else class="rounded-full flex items-center justify-center font-semibold shrink-0" :class="sizeClass" :style="style">{{ initials }}</span>
</template>

<script setup>
import { computed } from "vue"
const props = defineProps({
	name: { type: String, default: "" },
	src: { type: String, default: "" }, // optional photo URL; falls back to initials
	tint: String,
	ink: String,
	size: { type: String, default: "md" },
})
const initials = computed(() => {
	const p = (props.name || "").trim().split(/\s+/).filter(Boolean)
	return p.length ? (p[0][0] + (p[1]?.[0] || "")).toUpperCase() : "U"
})
const sizeClass = computed(
	() =>
		({ sm: "w-8 h-8 text-xs", md: "w-9 h-9 text-sm", lg: "w-12 h-12 text-base", xl: "w-16 h-16 text-lg", "2xl": "w-20 h-20 text-xl" }[props.size] ||
			"w-9 h-9 text-sm")
)
const style = computed(() => ({ background: props.tint || "var(--accent-soft-bg)", color: props.ink || "var(--accent-soft-text)" }))
</script>
