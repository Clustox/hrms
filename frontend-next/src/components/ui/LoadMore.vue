<template>
	<button
		v-if="show"
		type="button"
		data-testid="load-more"
		class="self-center mt-2 h-9 px-5 rounded-full border border-line-control text-sm font-medium text-ink-nav hover:bg-muted disabled:opacity-60 transition-colors"
		:disabled="loading"
		@click="$emit('more')"
	>
		{{ loading ? "Loading…" : label }}
	</button>
</template>

<script setup>
defineProps({
	show: { type: Boolean, default: false },
	loading: { type: Boolean, default: false },
	label: { type: String, default: "Load more" },
})
defineEmits(["more"])
</script>
