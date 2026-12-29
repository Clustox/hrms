<template>
	<button
		class="inline-flex items-center justify-center gap-2 font-semibold transition-transform active:scale-[0.97] disabled:opacity-50 disabled:pointer-events-none"
		:class="classes"
	>
		<slot name="prefix" />
		<slot />
	</button>
</template>

<script setup>
import { computed } from "vue"
const props = defineProps({
	variant: { type: String, default: "solid" },
	size: { type: String, default: "md" },
})
const classes = computed(() => {
	const v =
		{
			solid: "bg-ink text-surface",
			subtle: "bg-muted text-ink",
			outline: "border border-line-control bg-surface text-ink",
			accent: "bg-accent text-white",
			ghost: "text-ink hover:bg-muted",
		}[props.variant] || ""
	const s =
		{
			sm: "h-9 px-3 text-sm rounded-control",
			md: "h-11 px-4 text-sm rounded-button",
			lg: "h-[52px] px-5 text-[15px] rounded-button",
		}[props.size] || ""
	return `${v} ${s}`
})
</script>
