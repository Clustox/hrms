<template>
	<div class="p-7" data-testid="view-placeholder">
		<h1 class="font-display text-3xl font-semibold tracking-tight">{{ title }}</h1>
		<p class="text-ink-soft mt-2">This area is being rebuilt. Check back soon.</p>
	</div>
</template>

<script setup>
import { computed } from "vue"
import { useRoute } from "vue-router"
const route = useRoute()
const title = computed(() => route.meta?.title || "Coming soon")
</script>
