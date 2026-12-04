<template>
	<svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
		<circle v-if="circle" :cx="circle.cx" :cy="circle.cy" :r="circle.r" />
		<path v-if="path" :d="path" />
	</svg>
</template>

<script setup>
defineProps({
	path: { type: String, default: "" },
	size: { type: [Number, String], default: 18 },
	circle: { type: Object, default: null }, // { cx, cy, r }
})
</script>
